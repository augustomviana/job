"""Utilidades de texto: HTML -> texto puro e normalização para comparação."""
import html
import re
import unicodedata

_BLOCK = re.compile(r"<\s*(br|/p|/div|/li|/h[1-6]|/tr|/ul|/ol|p|div|h[1-6]|tr)\b[^>]*>", re.I)
_LI = re.compile(r"<\s*li\b[^>]*>", re.I)
_TAG = re.compile(r"<[^>]+>")
_SCRIPT = re.compile(r"<(script|style)\b.*?</\1>", re.I | re.S)


def html_to_text(raw: str | None) -> str:
    if not raw:
        return ""
    s = raw
    # Greenhouse devolve o HTML escapado (&lt;p&gt;); desescapa até sobrar HTML de verdade.
    for _ in range(2):
        if "&lt;" in s or "&gt;" in s:
            s = html.unescape(s)
    s = _SCRIPT.sub(" ", s)
    s = _LI.sub("\n• ", s)
    s = _BLOCK.sub("\n", s)
    s = _TAG.sub("", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", s)
    return "\n".join(line.strip() for line in s.split("\n")).strip()


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm(s: str | None) -> str:
    """Minúsculas, sem acento, pontuação leve vira espaço (mantém + # . / para C++, C#, Node.js, A/B)."""
    if not s:
        return ""
    s = strip_accents(s.lower())
    s = re.sub(r"[^a-z0-9+#./ ]+", " ", s)
    s = re.sub(r"(?<![a-z0-9])\.|\.(?![a-z0-9])", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def collapse_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()
