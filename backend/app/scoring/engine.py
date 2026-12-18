"""Cálculo determinístico da nota de aderência. Mesma vaga + mesmo perfil + mesmas configurações = mesma nota.
O LLM não participa daqui."""
from ..settings.service import AppSettings
from ..textutil import strip_accents
from .synonyms import SynonymIndex

SENIORITY_RANK = {"junior": 1, "pleno": 2, "senior": 3, "staff": 4, "principal": 5}
LANG_RANK = {"basico": 1, "intermediario": 2, "avancado": 3, "fluente": 4, "nativo": 5}
LANG_LABEL = {"basico": "básico", "intermediario": "intermediário", "avancado": "avançado",
              "fluente": "fluente", "nativo": "nativo"}
COMPONENT_LABEL = {
    "obrigatorias": "Competências obrigatórias",
    "desejaveis": "Competências desejáveis",
    "senioridade": "Senioridade",
    "dominio": "Domínio de negócio",
    "idioma": "Idioma",
    "anos": "Anos de experiência",
}


def band_for(score: float, s: AppSettings) -> str:
    if score >= s.bands.forte:
        return "FORTE"
    if score >= s.bands.media:
        return "MEDIA"
    return "FRACA"


def _best_skill(req: str, profile_skills: list[dict], idx: SynonymIndex, values: dict) -> tuple[dict | None, float]:
    best, best_v = None, 0.0
    for sk in profile_skills:
        if idx.matches(req, sk["name"]):
            v = values.get(sk["level"], 0.0)
            if v > best_v:
                best, best_v = sk, v
    return best, best_v


def _skills_component(reqs: list[str], profile: dict, idx: SynonymIndex, values: dict):
    matched, missing, partial = [], [], []
    total = 0.0
    for r in reqs:
        sk, v = _best_skill(r, profile.get("skills", []), idx, values)
        total += v
        if sk is None:
            missing.append(r)
        else:
            matched.append({"requirement": r, "skill": sk["name"], "level": sk["level"], "value": v})
            if v < 1.0:
                partial.append({"requirement": r, "skill": sk["name"], "level": sk["level"], "value": v})
    cov = total / len(reqs) if reqs else None
    return cov, matched, missing, partial


def compute_score(extraction: dict, profile: dict, s: AppSettings) -> dict:
    idx = SynonymIndex(s.synonyms)
    values = s.skill_level_values.model_dump()
    w = s.weights.model_dump()
    comps: dict[str, dict] = {}
    gaps: list[dict] = []  # {text, impact(pontos perdidos), kind}
    penalties: list[dict] = []
    wsum = sum(w.values()) or 1.0

    def pts(name: str, value: float) -> float:
        return w[name] / wsum * 100 * (1 - value)

    # 1. Competências obrigatórias
    req = extraction.get("required_skills") or []
    cov, matched_req, missing_req, partial_req = _skills_component(req, profile, idx, values)
    v_req = cov if cov is not None else 0.5
    comps["obrigatorias"] = {"value": v_req, "detail": (
        f"{len(matched_req)} de {len(req)} cobertas" if req else "A vaga não lista competências obrigatórias (neutro 50%)")}
    n = max(len(req), 1)
    for m in missing_req:
        gaps.append({"text": f"Falta competência obrigatória: {m}", "impact": w["obrigatorias"] / wsum * 100 / n,
                     "kind": "competencia"})
    for p in partial_req:
        gaps.append({"text": f"{p['requirement']}: você tem nível '{p['level']}', a vaga pede experiência",
                     "impact": w["obrigatorias"] / wsum * 100 / n * (1 - p["value"]), "kind": "competencia"})

    # 2. Desejáveis
    pref = extraction.get("preferred_skills") or []
    cov_p, matched_pref, missing_pref, _ = _skills_component(pref, profile, idx, values)
    v_pref = cov_p if cov_p is not None else 1.0
    comps["desejaveis"] = {"value": v_pref, "detail": (
        f"{len(matched_pref)} de {len(pref)} cobertas" if pref else "Sem desejáveis listadas")}
    for m in missing_pref:
        gaps.append({"text": f"Desejável ausente: {m}", "impact": w["desejaveis"] / wsum * 100 / max(len(pref), 1),
                     "kind": "competencia"})

    # 3. Senioridade
    job_lvl = extraction.get("seniority") or "nao_informado"
    my_lvl = profile.get("seniority") or "senior"
    jr, mr = SENIORITY_RANK.get(job_lvl), SENIORITY_RANK.get(my_lvl, 3)
    staff_penalty = False
    if jr is None:
        v_sen, det = 0.7, "Vaga não declara nível"
    else:
        diff = jr - mr
        if diff <= 0:
            v_sen = {0: 1.0, -1: 0.7}.get(diff, 0.4)
            det = f"Vaga {job_lvl}, você {my_lvl}" + (" (vaga abaixo do seu nível)" if diff < 0 else "")
        elif diff == 1 and jr < 4:
            v_sen, det = 0.4, f"Vaga {job_lvl}, um nível acima de você ({my_lvl})"
        else:
            v_sen, det = 0.0, f"Vaga {job_lvl}, acima do seu nível ({my_lvl})"
            staff_penalty = jr >= 4
    comps["senioridade"] = {"value": v_sen, "detail": det}
    if v_sen < 1:
        gaps.append({"text": f"Senioridade: {det}", "impact": pts("senioridade", v_sen), "kind": "senioridade"})
    if staff_penalty:
        penalties.append({"reason": f"Vaga {job_lvl} acima do seu nível", "factor": s.penalties.senioridade_staff})

    # 4. Domínio de negócio
    doms = extraction.get("business_domains") or []
    my_doms = profile.get("business_domains") or []
    if not doms:
        v_dom, det, missing_dom = 1.0, "Vaga sem domínio específico", []
    else:
        hit = [d for d in doms if any(idx.matches(d, m) for m in my_doms)]
        missing_dom = [d for d in doms if d not in hit]
        v_dom = len(hit) / len(doms)
        det = f"{len(hit)} de {len(doms)} domínios ({', '.join(hit) or 'nenhum'})"
    comps["dominio"] = {"value": v_dom, "detail": det}
    if missing_dom:
        gaps.append({"text": f"Domínio de negócio sem experiência: {', '.join(missing_dom)}",
                     "impact": pts("dominio", v_dom), "kind": "dominio"})

    # 5. Idioma
    my_langs = {strip_accents(l["language"].lower()): l["level"] for l in profile.get("languages", [])}
    for k in list(my_langs):
        alias = {"ingles": "english", "portugues": "portuguese", "espanhol": "spanish"}.get(k)
        if alias:
            my_langs[alias] = my_langs[k]
    # o campo "Nível de inglês" do perfil é o que vale para inglês
    my_langs["english"] = profile.get("english_level") or my_langs.get("english", "intermediario")
    my_langs.setdefault("portuguese", "nativo")
    v_lang, det_parts, lang_penalty = 1.0, [], False
    for lr in extraction.get("language_requirements") or []:
        lang = (lr.get("language") or "").lower()
        need = LANG_RANK.get(lr.get("level"), 3)
        have = LANG_RANK.get(my_langs.get(lang, "basico"), 1)
        gap = need - have
        if gap <= 0:
            continue
        v = 0.5 if gap == 1 else 0.0
        if not lr.get("required", True):
            v = max(v, 0.7)
        v_lang = min(v_lang, v)
        msg = (f"{lang.capitalize()} {LANG_LABEL.get(lr.get('level'), lr.get('level'))} "
               f"{'exigido' if lr.get('required', True) else 'desejável'}; seu nível: "
               f"{LANG_LABEL.get(my_langs.get(lang, 'basico'), my_langs.get(lang, 'basico'))}")
        det_parts.append(msg)
        if gap >= 2 and lr.get("required", True):
            lang_penalty = True
    comps["idioma"] = {"value": v_lang, "detail": "; ".join(det_parts) or "Atende os requisitos de idioma"}
    if v_lang < 1:
        gaps.append({"text": f"Idioma: {comps['idioma']['detail']}", "impact": pts("idioma", v_lang),
                     "kind": "idioma", "highlight": lang_penalty})
    if lang_penalty:
        penalties.append({"reason": f"Idioma: {comps['idioma']['detail']}", "factor": s.penalties.idioma_fluente})

    # 6. Anos de experiência
    need_y = extraction.get("years_experience_min")
    have_y = float(profile.get("years_experience") or 0)
    if not need_y:
        v_y, det = 1.0, "Vaga não exige anos mínimos"
    else:
        v_y = 1.0 if have_y >= need_y else max(0.0, have_y / need_y)
        det = f"Pede {need_y:g}+ anos; você tem {have_y:g}"
    comps["anos"] = {"value": v_y, "detail": det}
    if v_y < 1:
        gaps.append({"text": f"Experiência: {det}", "impact": pts("anos", v_y), "kind": "anos"})

    # Soma ponderada
    raw = sum(w[k] * comps[k]["value"] for k in comps) / wsum * 100
    factor = 1.0
    for p in penalties:
        factor *= p["factor"]
    score = round(raw * factor, 1)

    for k, c in comps.items():
        c["label"] = COMPONENT_LABEL[k]
        c["weight"] = w[k]
        c["points"] = round(w[k] / wsum * 100 * c["value"], 1)
        c["max_points"] = round(w[k] / wsum * 100, 1)
        c["value"] = round(c["value"], 3)

    gaps.sort(key=lambda g: (-g.get("highlight", False), -g["impact"]))
    for g in gaps:
        g["impact"] = round(g["impact"], 1)
    matches = [{"requirement": m["requirement"], "skill": m["skill"], "level": m["level"], "kind": "obrigatoria"}
               for m in matched_req] + \
              [{"requirement": m["requirement"], "skill": m["skill"], "level": m["level"], "kind": "desejavel"}
               for m in matched_pref]
    return {
        "score": score,
        "raw_score": round(raw, 1),
        "band": band_for(score, s),
        "components": comps,
        "penalties": penalties,
        "top_gaps": gaps[:3],
        "all_gaps": gaps,
        "matches": matches,
    }


def recommendation(result: dict | None, eligibility: str | None, eligibility_reason: str | None) -> str:
    if eligibility == "INELEGIVEL":
        return f"Não se candidate: {eligibility_reason or 'restrição de local/autorização'}."
    if not result:
        return "Sem nota ainda."
    gap = result["top_gaps"][0]["text"] if result["top_gaps"] else None
    strong = [m["skill"] for m in result["matches"] if m["level"] == "producao"][:3]
    band = result["band"]
    if band == "FORTE":
        txt = "Boa aderência: vale se candidatar" + (f"; destaque {', '.join(strong)}" if strong else "") + "."
    elif band == "MEDIA":
        txt = "Aderência média: candidate-se se der para contornar " + (f"'{gap}'" if gap else "as lacunas") + "."
    else:
        txt = "Aderência fraca" + (f": principal obstáculo é '{gap}'" if gap else "") + "."
    if eligibility == "VERIFICAR":
        txt += " Antes, confirme se a empresa contrata no Brasil."
    return txt
