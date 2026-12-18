"""Compara o perfil recém-extraído com o perfil salvo, item a item, para você aceitar ou não cada mudança."""
from ..textutil import norm

LANG_ALIAS = {"ingles": "english", "portugues": "portuguese", "espanhol": "spanish", "frances": "french",
              "alemao": "german", "italiano": "italian"}


def _lang(name: str) -> str:
    n = norm(name)
    return LANG_ALIAS.get(n, n)


def profile_diff(saved: dict | None, new: dict) -> list[dict]:
    if not saved:
        return []
    out: list[dict] = []
    for field, label in [("current_title", "Cargo atual"), ("seniority", "Senioridade"),
                         ("years_experience", "Anos de experiência"), ("english_level", "Nível de inglês"),
                         ("location", "Localização"), ("name", "Nome")]:
        a, b = saved.get(field), new.get(field)
        if b not in (None, "") and a != b:
            out.append({"id": f"field:{field}", "kind": "campo", "field": field, "label": label,
                        "saved": a, "new": b})

    s_sk = {norm(s["name"]): s for s in saved.get("skills", [])}
    n_sk = {norm(s["name"]): s for s in new.get("skills", [])}
    for k, s in n_sk.items():
        if k not in s_sk:
            out.append({"id": f"skill+:{k}", "kind": "competencia_nova", "label": f"Nova competência: {s['name']}",
                        "saved": None, "new": s})
        elif s_sk[k]["level"] != s["level"]:
            out.append({"id": f"skill~:{k}", "kind": "competencia_nivel",
                        "label": f"{s['name']}: nível {s_sk[k]['level']} → {s['level']}", "saved": s_sk[k], "new": s})
    for k, s in s_sk.items():
        if k not in n_sk:
            out.append({"id": f"skill-:{k}", "kind": "competencia_ausente",
                        "label": f"{s['name']} não aparece nos currículos (remover?)", "saved": s, "new": None})

    s_d = {norm(d): d for d in saved.get("business_domains", [])}
    for d in new.get("business_domains", []):
        if norm(d) not in s_d:
            out.append({"id": f"domain+:{norm(d)}", "kind": "dominio_novo", "label": f"Novo domínio: {d}",
                        "saved": None, "new": d})
    s_l = {_lang(l["language"]): l for l in saved.get("languages", [])}
    for l in new.get("languages", []):
        old = s_l.get(_lang(l["language"]))
        if not old or old["level"] != l["level"]:
            out.append({"id": f"lang:{_lang(l['language'])}", "kind": "idioma",
                        "label": f"Idioma {l['language']}: {old['level'] if old else '—'} → {l['level']}",
                        "saved": old, "new": l})
    return out
