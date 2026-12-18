import re

from ..textutil import norm


def build_matcher(keywords: list[str]):
    pats = [re.compile(rf"(?<![a-z0-9]){re.escape(norm(k))}(?![a-z0-9])") for k in keywords if norm(k)]

    def matches(title: str) -> bool:
        t = norm(title)
        return any(p.search(t) for p in pats)

    return matches
