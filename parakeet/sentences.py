"""Splits long text, because the voice speaks at most 30 seconds at a time."""
import re

# About 20 seconds. A digit takes as long to say as several letters.
LIMIT = 300
DIGIT = 6


def length(text):
    return len(text) + (DIGIT - 1) * sum(character.isdigit() for character in text)


def split_text(text):
    """Parts short enough to speak, cut after a sentence if possible, or else after a comma or a word."""
    return pack(text.strip(), [r"(?<=[.!?…:;])\s+|\n+", r"(?<=,)\s+", r"\s+"])


def pack(text, separators):
    if length(text) <= LIMIT:
        return [text] if text else []
    if not separators:
        half = len(text) // 2
        return pack(text[:half], []) + pack(text[half:], [])
    parts, current = [], ""
    for piece in re.split(separators[0], text):
        joined = f"{current} {piece}".strip()
        if length(joined) <= LIMIT:
            current = joined
            continue
        if current:
            parts.append(current)
        *whole, current = pack(piece, separators[1:]) or [""]
        parts += whole
    return parts + [current] if current else parts
