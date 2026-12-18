import re

from ..textutil import norm


class SynonymIndex:
    """Mapeia qualquer apelido para a forma canônica e compara termos de forma tolerante."""

    def __init__(self, synonyms: dict[str, list[str]]):
        self.alias: dict[str, str] = {}
        for canonical, aliases in synonyms.items():
            c = norm(canonical)
            self.alias[c] = c
            for a in aliases:
                self.alias[norm(a)] = c

    def canon(self, term: str) -> str:
        t = norm(term)
        if t in self.alias:
            return self.alias[t]
        # tira sufixos comuns: "python programming", "sql skills", "experience with dbt"
        t2 = re.sub(r"^(experience (with|in) |proficiency (with|in) |knowledge of |strong )", "", t)
        t2 = re.sub(r" (programming|skills?|experience|language|development|tools?)$", "", t2)
        return self.alias.get(t2, t2)

    def matches(self, a: str, b: str) -> bool:
        ca, cb = self.canon(a), self.canon(b)
        if not ca or not cb:
            return False
        if ca == cb:
            return True
        short, long_ = (ca, cb) if len(ca) <= len(cb) else (cb, ca)
        if len(short) < 2:
            return False
        # palavra inteira contida: "python" em "python (pandas)"; evita "sql" em "nosql"
        if re.search(rf"(?<![a-z0-9]){re.escape(short)}(?![a-z0-9])", long_):
            return True
        # o termo longo contém um apelido do curto
        return any(
            self.alias.get(al) == short and re.search(rf"(?<![a-z0-9]){re.escape(al)}(?![a-z0-9])", long_)
            for al in self.alias
            if len(al) >= 2
        )
