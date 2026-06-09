from __future__ import annotations


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def find_first_keyword(text: str, keywords: tuple[str, ...]) -> str | None:
    for keyword in keywords:
        if keyword in text:
            return keyword
    return None

