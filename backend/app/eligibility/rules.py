"""Elegibilidade. 1ª checagem: regras em código sobre o texto bruto (antes do LLM).
2ª checagem: campos de restrição extraídos pelo LLM. Sempre guarda o trecho literal que justificou."""
import re
from dataclasses import dataclass

from ..textutil import collapse_ws, strip_accents

ELEGIVEL, INELEGIVEL, VERIFICAR = "ELEGIVEL", "INELEGIVEL", "VERIFICAR"

US = r"(?:U\.?\s?S\.?A?\.?(?![a-z])|United\s+States(?:\s+of\s+America)?|American?(?![a-z]))"

# Termos que indicam que alguém no Brasil pode trabalhar.
POSITIVE_RE = re.compile(
    r"\b(brazil|brasil|latam|latin\s+america|america\s+latina|south\s+america|americas|worldwide|"
    r"anywhere(?!\s+in\s+the\s+(?:us|u\.s|united|uk|eu))|work\s+from\s+anywhere|global(?:ly)?\s+remote|"
    r"remote\s*[-–(]?\s*global|fully\s+distributed|sao\s+paulo|curitiba|rio\s+de\s+janeiro)\b",
    re.I,
)

LATAM_COUNTRIES = {
    "argentina", "bolivia", "chile", "colombia", "costa rica", "cuba", "ecuador", "el salvador", "guatemala",
    "honduras", "mexico", "nicaragua", "panama", "paraguay", "peru", "dominican republic", "uruguay", "venezuela",
    "puerto rico",
}
BR_TERMS = {"brazil", "brasil", "latam", "latin america", "america latina", "south america", "americas",
            "worldwide", "global", "anywhere"}

# Exigências que eliminam a vaga mesmo se houver menção positiva.
HARD_RULES: list[tuple[str, re.Pattern]] = [
    ("Exige cidadania americana", re.compile(
        rf"\b(?:must|need\s+to|required\s+to|should)\s+(?:be|hold)\s+(?:an?\s+)?{US}\s+citizens?", re.I)),
    ("Exige cidadania americana", re.compile(
        rf"\b{US}\s+citizenship\s+(?:is\s+|status\s+is\s+)?(?:required|mandatory|needed|a\s+requirement)", re.I)),
    ("Exige cidadania americana", re.compile(rf"\brequires?\s+(?:active\s+)?{US}\s+citizenship", re.I)),
    ("Exige cidadania americana", re.compile(rf"\b{US}\s+citizens?\s+only\b", re.I)),
    ("Exige cidadania americana", re.compile(rf"\bopen\s+(?:only\s+)?to\s+{US}\s+citizens", re.I)),
    ("Exige cidadania", re.compile(r"\bcitizenship\s+(?:is\s+)?required\b", re.I)),
    ("Exige cidadania", re.compile(r"\bmust\s+(?:be|hold)\s+(?:a\s+)?(?:\w+\s+)?citizen(?:ship)?\s+(?:of|in)\b", re.I)),
    ("Exige clearance de governo", re.compile(
        r"\b(?:active\s+|current\s+)?(?:security|government|secret|top[\s-]secret|ts/sci|public[\s-]trust|dod)\s+"
        r"clearance", re.I)),
    ("Exige clearance de governo", re.compile(r"\bclearance\s+(?:is\s+)?required\b", re.I)),
    ("Exige green card", re.compile(r"\bgreen\s+card\b", re.I)),
    ("Exige residência nos EUA", re.compile(
        rf"\b(?:must|required\s+to|need\s+to|should)\s+(?:currently\s+)?(?:be\s+)?(?:reside|live|be\s+located|"
        rf"be\s+based|located|based|residing|living)\s+(?:in|within)\s+(?:the\s+)?(?:{US}|contiguous|continental|"
        rf"lower\s+48)", re.I)),
    ("Exige residência nos EUA", re.compile(
        rf"\b(?:{US})[\s-](?:based\s+)?(?:residents?|candidates|applicants)\s+only\b", re.I)),
    ("Exige residência nos EUA", re.compile(
        rf"\b(?:only|exclusively)\s+(?:open\s+to|considering|accepting|hiring|available\s+to|for)\s+"
        rf"(?:candidates|applicants|residents|people|individuals)?\s*(?:who\s+(?:are\s+)?(?:currently\s+)?)?"
        rf"(?:located|based|residing|living|reside|live)?\s*(?:in|within)\s+(?:the\s+)?{US}", re.I)),
    ("Exige residência nos EUA", re.compile(rf"\b(?:remote|position)\s*[-–(,:]?\s*{US}\s+only\b", re.I)),
    ("Exige residência nos EUA", re.compile(
        # precisa falar da vaga ("opportunity/role/position ... for US-based employees"); evita textos jurídicos
        # padrão como "...Fair Chance Act, for US-based candidates"
        rf"\b(?:opportunity|role|position|job|opening|open|available|hiring|only)\s+(?:[\w-]+\s+){{0,3}}?"
        rf"(?:for|to)\s+(?:the\s+)?{US}[\s-]based\s+(?:employees|candidates|applicants|"
        rf"individuals|residents|talent)", re.I)),
    ("Exige residência nos EUA", re.compile(
        rf"\b(?:open|available)\s+(?:only\s+)?to\s+(?:residents|candidates|applicants)\s+(?:of|in)\s+(?:the\s+)?{US}",
        re.I)),
    ("Exige autorização de trabalho nos EUA", re.compile(
        rf"\b(?:authorized|authorization|eligible|legally\s+(?:authorized|able|entitled))\s+to\s+work\s+"
        rf"(?:in|within)\s+(?:the\s+)?{US}", re.I)),
    ("Exige autorização de trabalho nos EUA", re.compile(
        rf"\b(?:{US})\s+work\s+authori[sz]ation\b|\bwork\s+authori[sz]ation\s+(?:in|for)\s+(?:the\s+)?{US}", re.I)),
]

# "Sem patrocínio de visto": elimina, a não ser que a vaga aceite Brasil/LATAM/global.
SOFT_RULES: list[tuple[str, re.Pattern]] = [
    ("Não oferece patrocínio de visto", re.compile(r"\bno\s+(?:visa\s+|immigration\s+|work\s+visa\s+)?sponsorship", re.I)),
    ("Não oferece patrocínio de visto", re.compile(
        r"\b(?:not|unable\s+to|cannot|can't|won't|will\s+not|do\s+not|does\s+not|don't|are\s+not\s+able\s+to)\s+"
        r"(?:currently\s+)?(?:be\s+able\s+to\s+)?(?:provide|offer|support|sponsor|consider)\w*\s+(?:any\s+)?"
        r"(?:candidates\s+(?:who|that)\s+require\s+)?(?:visa|immigration|employment|work\s+(?:visa|permit))?\s*"
        r"(?:sponsorship|visas?)", re.I)),
    ("Não oferece patrocínio de visto", re.compile(
        r"\bwithout\s+(?:the\s+need\s+for\s+|requiring\s+)?(?:current\s+or\s+future\s+|now\s+or\s+in\s+the\s+future\s+)?"
        r"(?:visa\s+|employer\s+|immigration\s+)?sponsorship", re.I)),
    ("Não oferece patrocínio de visto", re.compile(r"\bsponsorship\s+(?:is\s+)?(?:not\s+(?:available|offered|provided)|unavailable)", re.I)),
]

# Outros países ou cidades fora do Brasil/LATAM no campo de local.
NON_BR_PLACES = re.compile(
    rf"\b(?:{US}|US-Remote|Remote[\s-]+US|North\s+America|Canada|United\s+Kingdom|UK|England|London|Ireland|"
    r"Germany|Berlin|France|Paris|Spain|Madrid|Barcelona|Portugal|Lisbon|Netherlands|Amsterdam|Poland|Europe|"
    r"EU|EMEA|APAC|India|Bangalore|Bengaluru|Singapore|Australia|Sydney|Japan|Tokyo|Israel|Tel\s+Aviv|"
    r"Switzerland|Zurich|Sweden|Stockholm|Denmark|Norway|Finland|Italy|Romania|Ukraine|Philippines|"
    r"New\s+York|NYC|San\s+Francisco|Seattle|Austin|Boston|Chicago|Los\s+Angeles|Denver|Atlanta|Toronto|"
    r"Vancouver|Montreal|Dublin|Munich|Hamburg|Warsaw|Krakow|Prague|Czech|Austria|Vienna|Belgium|Brussels|"
    r"Estonia|Tallinn|Korea|Seoul|China|Beijing|Shanghai|Hong\s+Kong|Taiwan|Taipei|New\s+Zealand|"
    r"South\s+Africa|Dubai|UAE|United\s+Arab\s+Emirates|Saudi|Riyadh|Nigeria|Kenya|Egypt|Turkey|Istanbul|"
    r"Vietnam|Indonesia|Malaysia|Thailand|Pakistan|CET|PST|EST)\b"
)
US_STATE_CODE = re.compile(r",\s*(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|"
                           r"O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b")
TIMEZONE_ONLY = re.compile(r"time\s*zone|timezone|hours|overlap|utc|gmt|business\s+hours", re.I)


ONSITE_RE = re.compile(r"\b(hybrid|h[ií]brido|on[\s-]?site|in[\s-]office|presencial|office[\s-]based)\b", re.I)
REMOTE_RE = re.compile(r"\b(remote|remoto|anywhere|distributed|work\s+from\s+home|wfh)\b", re.I)
# Frases que configuram exigência EXPLÍCITA de autorização/cidadania/visto (e não só um local).
EXPLICIT_RE = re.compile(r"authori[sz]|eligib|citizen|visa|sponsor|permit|right\s+to\s+work|green\s+card", re.I)
# Trechos sobre salário/benefícios citam país ("salary range for US residents") sem exigir nada da pessoa.
PAY_CONTEXT_RE = re.compile(r"salary|compensation|pay\s+range|base\s+pay|benefits|equity|bonus", re.I)

# Fontes que só publicam vagas remotas.
REMOTE_BOARDS = {"remotive", "remoteok", "himalayas"}


@dataclass
class EligibilityResult:
    status: str | None  # ELEGIVEL | INELEGIVEL | VERIFICAR | None (sem conclusão)
    reason: str | None = None
    snippet: str | None = None
    source: str = "regra"
    remote_abroad: bool = False  # vaga remota cujo local aponta só para fora do Brasil (sem frase explícita)


def _sentence(text: str, start: int, end: int) -> str:
    """Devolve a frase onde o trecho apareceu, literal (só espaços normalizados)."""
    left = max(text.rfind(".", 0, start), text.rfind("\n", 0, start), text.rfind("•", 0, start))
    right_candidates = [i for i in (text.find(".", end), text.find("\n", end)) if i != -1]
    right = min(right_candidates) if right_candidates else len(text)
    s = collapse_ws(text[left + 1 : right + 1])
    if len(s) > 400:
        s = collapse_ws(text[max(0, start - 150) : min(len(text), end + 150)])
    return s


def has_positive_signal(text: str) -> re.Match | None:
    return POSITIVE_RE.search(strip_accents(text))


def check_rules(title: str, location: str, description: str, remote_board: bool = False) -> EligibilityResult:
    """1ª checagem. Nível 1 (INELEGIVEL): frase explícita de cidadania, residência, autorização, clearance ou
    'no sponsorship', ou trabalho presencial/híbrido fora do Brasil. Nível 2 (VERIFICAR): vaga remota em que só
    o campo de local aponta para outro país."""
    full = f"{title}\n{location}\n{description}"
    full_noacc = strip_accents(full)

    for reason, rx in HARD_RULES:
        m = rx.search(full_noacc)
        if m:
            return EligibilityResult(INELEGIVEL, reason, _sentence(full_noacc, m.start(), m.end()))

    loc_positive = has_positive_signal(location or "")
    text_positive = has_positive_signal(full)

    for reason, rx in SOFT_RULES:
        m = rx.search(full_noacc)
        if m and not text_positive:
            return EligibilityResult(INELEGIVEL, reason, _sentence(full_noacc, m.start(), m.end()))

    # "must be located/based in X" com X fora do Brasil/LATAM (frase explícita de residência).
    m = re.search(
        r"\b(?:must|required\s+to|need\s+to)\s+(?:be\s+)?(?:reside|live|be\s+located|be\s+based|located|based|"
        r"residing)\s+(?:in|within)\s+(?:the\s+)?(?:one\s+of\s+the\s+following\s+)?([^.;\n]{2,60})",
        full_noacc, re.I,
    )
    if m and not TIMEZONE_ONLY.search(m.group(1)):
        place = m.group(1).lower()
        if not any(t in place for t in BR_TERMS) and not any(c in place for c in LATAM_COUNTRIES):
            return EligibilityResult(INELEGIVEL, "Exige residência fora do Brasil/LATAM",
                                     _sentence(full_noacc, m.start(), m.end()))

    # Local declarado fora do Brasil/LATAM, sem alternativa positiva no campo de local.
    if location and not loc_positive:
        loc = location.strip()
        if NON_BR_PLACES.search(loc) or US_STATE_CODE.search(loc):
            if ONSITE_RE.search(loc):
                return EligibilityResult(INELEGIVEL, "Trabalho presencial/híbrido fora do Brasil", f"Local: {loc}")
            if remote_board or REMOTE_RE.search(loc):
                return EligibilityResult(None, "Vaga remota anunciada só para fora do Brasil", f"Local: {loc}",
                                         remote_abroad=True)
            # só a cidade/país, sem dizer se é remota: o LLM decide pelo modelo de trabalho
            return EligibilityResult(None, "Local fora do Brasil, modelo de trabalho não declarado", f"Local: {loc}",
                                     remote_abroad=True)

    if loc_positive or text_positive:
        mm = loc_positive or text_positive
        src = location if loc_positive else full
        snippet = f"Local: {location}" if loc_positive else _sentence(strip_accents(src), mm.start(), mm.end())
        return EligibilityResult(ELEGIVEL, "Aceita Brasil/LATAM/qualquer país", snippet)

    return EligibilityResult(None)  # sem conclusão: depende do LLM


def _is_br_ok(countries: list[str]) -> bool:
    return any(any(t in strip_accents(c.lower()) for t in BR_TERMS) for c in countries)


def _all_latam(countries: list[str]) -> bool:
    return bool(countries) and all(strip_accents(c.lower()).strip() in LATAM_COUNTRIES for c in countries)


def _literal_evidence(evidence: str | None, text: str) -> str | None:
    if not evidence:
        return None
    if collapse_ws(evidence).lower() in collapse_ws(text).lower():
        return evidence.strip()
    return f"{evidence.strip()} (atenção: trecho citado pelo LLM não aparece literalmente no texto)"


def _explicit(evidence: str | None, text: str) -> bool:
    """O trecho citado pelo LLM existe no texto e fala de autorização/cidadania/visto/residência?"""
    return bool(evidence) and collapse_ws(evidence).lower() in collapse_ws(text).lower() \
        and bool(EXPLICIT_RE.search(evidence)) and not PAY_CONTEXT_RE.search(evidence)


def check_llm(extraction: dict, full_text: str) -> EligibilityResult:
    """2ª checagem, usando os campos extraídos pelo LLM."""
    wr = extraction.get("work_restrictions") or {}
    raw_ev = wr.get("evidence")
    ev = _literal_evidence(raw_ev, full_text)
    explicit = _explicit(raw_ev, full_text)
    scope = wr.get("remote_scope") or "nao_informado"
    allowed = wr.get("allowed_countries") or []
    auth = wr.get("requires_work_authorization_in") or []
    mode = extraction.get("work_mode") or "nao_informado"
    abroad = [c for c in (auth or allowed) if not _is_br_ok([c])]

    if wr.get("requires_security_clearance"):
        return EligibilityResult(INELEGIVEL, "Exige clearance de governo (LLM)", ev, "llm")
    if wr.get("requires_citizenship") and explicit:
        return EligibilityResult(INELEGIVEL, "Exige cidadania (LLM)", ev, "llm")
    if mode in ("presencial", "hibrido") and not (_is_br_ok(allowed) or scope in ("brasil", "latam")):
        return EligibilityResult(INELEGIVEL, f"Trabalho {mode} fora do Brasil (LLM)", ev, "llm")
    if auth and not _is_br_ok(auth) and explicit:
        if _all_latam(auth):
            return EligibilityResult(VERIFICAR, f"Exige autorização de trabalho em {', '.join(auth)}", ev, "llm")
        return EligibilityResult(INELEGIVEL, f"Exige autorização de trabalho em {', '.join(auth)} (LLM)", ev, "llm")
    if wr.get("visa_sponsorship") == "nao_oferece" and explicit and scope not in ("global", "latam", "brasil"):
        return EligibilityResult(INELEGIVEL, "Não oferece patrocínio de visto (LLM)", ev, "llm")
    if scope in ("global", "latam", "brasil") or _is_br_ok(allowed):
        return EligibilityResult(ELEGIVEL, "Aceita Brasil/LATAM/qualquer país (LLM)", ev, "llm")
    if (scope == "pais_especifico" and allowed) or abroad:
        where = ", ".join(abroad or allowed)
        return EligibilityResult(VERIFICAR, f"Remota, mas anunciada para {where}: confirme se contratam no Brasil "
                                            f"(ex.: como contractor)", ev, "llm", remote_abroad=True)
    return EligibilityResult(None)


def decide(title: str, location: str, description: str, extraction: dict | None,
           remote_board: bool = False) -> EligibilityResult:
    """Combina as duas checagens. Regra que elimina vence; depois o LLM; sem local declarado => VERIFICAR."""
    rule = check_rules(title, location, description, remote_board)
    if rule.status == INELEGIVEL:
        return rule
    if extraction:
        llm = check_llm(extraction, f"{title}\n{location}\n{description}")
        if llm.status in (INELEGIVEL, VERIFICAR):
            return llm
        if rule.status == ELEGIVEL:
            return rule
        if llm.status == ELEGIVEL and not rule.remote_abroad:
            return llm
    elif rule.status == ELEGIVEL:
        return rule
    if rule.remote_abroad:
        return EligibilityResult(VERIFICAR, "Remota, mas anunciada só para fora do Brasil: confirme se contratam no "
                                            "Brasil (ex.: como contractor)", rule.snippet, "regra", True)
    return EligibilityResult(VERIFICAR, "A vaga não declara de onde aceita candidatos", None, "regra")
