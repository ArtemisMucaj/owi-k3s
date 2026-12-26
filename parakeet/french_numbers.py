"""Writes the numbers of French text in words, for a voice that cannot read digits."""
import re

from num2words import num2words

SPACE = "[   ]"
NUMBER = rf"\d+(?:{SPACE}\d{{3}})*(?![\d])"
CURRENCIES = {"€": "euro", "euro": "euro", "euros": "euro", "$": "dollar", "dollar": "dollar", "dollars": "dollar"}


def words(digits):
    """A whole number. Its leading zeros are said, and a very long one is a series of digits."""
    digits = re.sub(SPACE, "", digits)
    if len(digits) > 12:
        return " ".join(num2words(int(digit), lang="fr") for digit in digits)
    zeros = len(digits) - len(digits.lstrip("0"))
    if zeros == len(digits):
        return " ".join(["zéro"] * zeros)
    return " ".join(["zéro"] * zeros + [num2words(int(digits), lang="fr")])


def feminine(text):
    return f"{text}e" if re.search(r"\bun$", text) else text


def plural(count, name):
    return name if int(re.sub(SPACE, "", count)) < 2 else f"{name}s"


def time(match):
    hours, minutes = match.groups()
    said = f"{feminine(words(str(int(hours))))} {plural(hours, 'heure')}"
    return said if not minutes or minutes == "00" else f"{said} {words(minutes)}"


def price(match):
    whole, cents, name = match[1], match[2], CURRENCIES[match[3].lower()]
    said = f"{words(whole)} {plural(whole, name)}"
    return said if not cents or not int(cents) else f"{said} {words(cents.ljust(2, '0'))}"


def ordinal(match):
    number, ending = int(match[1]), match[2]
    if number == 1:
        return "première" if ending in ("re", "ère") else "premier"
    return num2words(number, lang="fr", to="ordinal")


def decimal(match):
    return f"{words(match[1])} virgule {words(match[2])}"


RULES = [
    (r"\d+(?:\.\d+){2,}", lambda match: match[0].replace(".", " point ")),  # versions, like 1.37.4
    (r"\b(\d{1,2}) ?[hH] ?([0-5]\d)?\b", time),
    (r"\b([01]?\d|2[0-3]):([0-5]\d)\b", time),
    (rf"(?<![\d.,])({NUMBER})(?:[.,](\d{{1,2}}))?{SPACE}?(€|\$|(?:euros?|dollars?)\b)", price),
    (rf"([$€])({NUMBER})(?:[.,](\d{{1,2}}))?", lambda match: price((None, match[2], match[3], match[1]))),
    (r"\b(\d+)(ers?|res?|ères?|es?|èmes?|nds?|ndes?)\b", ordinal),
    (rf"(?<=\d){SPACE}?%", " pour cent"),
    (rf"(?<=\d){SPACE}?°C?\b", " degrés"),
    (r"(?<=\d)°", " degrés"),
    (r"(?<![\w.,])[-−](?=\d)", "moins "),
    (rf"(?<![\d.,])({NUMBER})[.,](\d+)(?![\d]|[.,]\d)", decimal),
    (NUMBER, lambda match: f" {words(match[0])} "),
]


def spell_numbers(text):
    if not re.search(r"\d", text):
        return text
    for pattern, replacement in RULES:
        text = re.sub(pattern, replacement, text)
    return re.sub(r"\s+([.,;:!?…)])", r"\1", re.sub(r"[ \t  ]+", " ", text)).strip()
