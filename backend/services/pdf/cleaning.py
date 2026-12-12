from __future__ import annotations

import re


_PAGE_NUMBER = re.compile(r"\d{1,4}")


def clean_text(text: str) -> str:
    """Normalize whitespace without stripping scientific tokens or notation."""
    if not text:
        return ""
    cleaned = text.replace("\x00", "")
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = cleaned.replace("\u00a0", " ")
    kept_lines: list[str] = []
    for line in cleaned.split("\n"):
        stripped = line.strip()
        if _PAGE_NUMBER.fullmatch(stripped):
            continue
        kept_lines.append(line.rstrip())
    cleaned = "\n".join(kept_lines)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
