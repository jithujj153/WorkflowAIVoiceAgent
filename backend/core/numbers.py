"""Hinglish number read-back and parsing. Values are computed here, not by the model."""

from __future__ import annotations

import re

ONES = ["", "ek", "do", "teen", "chaar", "paanch", "chhe", "saat", "aath", "nau"]
TEENS = ["das", "gyarah", "barah", "terah", "chaudah", "pandrah", "solah", "satrah", "atharah", "unnis"]
TENS = ["", "", "bees", "tees", "chaalees", "pachaas", "saath", "sattar", "assi", "nabbe"]

WORDS = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6,
    "saat": 7, "sat": 7, "aath": 8, "ath": 8, "nau": 9,
    "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "pandra": 15, "solah": 16, "satrah": 17, "atharah": 18,
    "unnis": 19, "bees": 20, "tees": 30, "chalees": 40, "chaalees": 40,
    "pachaas": 50, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
    "zero": 0, "shunya": 0,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
MULTIPLIERS = {
    "sau": 100, "hundred": 100,
    "hazaar": 1000, "hazar": 1000, "thousand": 1000,
}
CORRECTION = re.compile(r"\b(?:nahi|nahin|no|wait)\b", re.IGNORECASE)
MACHINE = re.compile(
    r"\b(?:machine\s*(?:number\s*)?(?P<name>3|4|three|four|teen|chaar)|m(?P<short>[34]))\b",
    re.IGNORECASE,
)
UNIT_KG = re.compile(r"\b(?:kilo|kilogram|kg)\b", re.IGNORECASE)


def _under_100(n: int) -> str:
    if n < 10:
        return ONES[n]
    if n < 20:
        return TEENS[n - 10]
    ten, one = divmod(n, 10)
    return TENS[ten] if not one else f"{TENS[ten]} {ONES[one]}"


def hindi_words(value: int) -> str:
    """Digits stay in the read-back; this is the words half."""
    if value < 0:
        raise ValueError("value must be >= 0")
    if value == 0:
        return "shunya"
    parts: list[str] = []
    hazaar, rest = divmod(value, 1000)
    if hazaar:
        parts.append(f"{_under_100(hazaar)} hazaar".strip())
    if rest >= 100:
        hundreds, rest = divmod(rest, 100)
        parts.append(f"{ONES[hundreds]} sau")
    if rest:
        parts.append(_under_100(rest))
    return " ".join(parts)


def readback(value: int, unit: str = "pcs") -> str:
    words = hindi_words(value)
    if unit == "kg":
        return f"{value:,} kg, {words} kilo, sahi?"
    return f"{value:,}, {words}, sahi?"


def _strip_machines(text: str) -> str:
    return MACHINE.sub(" ", text)


def machine_of(text: str) -> str | None:
    match = MACHINE.search(text or "")
    if not match:
        return None
    token = (match.group("name") or match.group("short") or "").lower()
    if token in {"4", "four", "chaar"}:
        return "M4"
    if token in {"3", "three", "teen"}:
        return "M3"
    return None


def unit_of(text: str) -> str:
    return "kg" if UNIT_KG.search(text or "") else "pcs"


def _parse_tokens(tokens: list[str]) -> int | None:
    digits = [int(token) for token in tokens if token.isdigit()]
    if digits:
        return digits[-1]
    total = 0
    current = 0
    seen = False
    for token in tokens:
        if token in MULTIPLIERS:
            seen = True
            factor = MULTIPLIERS[token]
            current = (current or 1) * factor
            if factor == 1000:
                total += current
                current = 0
        elif token in WORDS:
            seen = True
            current += WORDS[token]
    if not seen:
        return None
    return total + current


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z]+|\d+", _strip_machines(text).lower())


def parse_number(text: str) -> int | None:
    return _parse_tokens(_tokens(text))


def parse_utterance(text: str) -> dict:
    """Pull the number the speaker settled on, plus a discarded self-correction."""
    raw = text or ""
    parts = CORRECTION.split(raw)
    final = parts[-1]
    discarded = None
    if len(parts) > 1:
        for earlier in parts[:-1]:
            found = parse_number(earlier)
            if found is not None:
                discarded = found
    value = parse_number(final)
    return {
        "value": value,
        "unit": unit_of(final if len(parts) > 1 else raw),
        "machine": machine_of(raw),
        "discarded": discarded,
    }
