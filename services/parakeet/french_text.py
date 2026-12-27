"""Writes the numbers and symbols of French text in words, for a voice that only reads letters."""
import re

from num2words import num2words

SPACE = "[   ]"
NUMBER = rf"\d+(?:{SPACE}\d{{3}})*(?![\d])"
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
FRACTIONS = {2: "demi", 3: "tiers", 4: "quart"}
ROMAN = {"I": 1, "V": 5, "X": 10}
# After a number. The ones in "per" keep their singular.
UNITS = {
    "km": "kilomètre", "m": "mètre", "cm": "centimètre", "mm": "millimètre", "kg": "kilo", "g": "gramme", "mg": "milligramme",
    "l": "litre", "L": "litre", "cl": "centilitre", "ml": "millilitre", "min": "minute", "s": "seconde", "ms": "milliseconde",
    "Ko": "kilo-octet", "Mo": "méga-octet", "Go": "giga-octet", "To": "téra-octet", "W": "watt", "kW": "kilowatt",
    "kWh": "kilowattheure", "V": "volt", "Hz": "hertz", "MHz": "mégahertz", "GHz": "gigahertz", "m²": "mètre carré", "m2": "mètre carré",
}
FEMININE = {"minute", "seconde", "milliseconde"}
PER = {"h": "heure", "s": "seconde", "min": "minute", "mois": "mois", "an": "an", "jour": "jour", "kg": "kilo", "l": "litre",
       "L": "litre", "m²": "mètre carré", "m2": "mètre carré", "personne": "personne"}
SYMBOLS = {"&": "et", "+": "plus", "=": "égale", "@": "arobase", "×": "fois", "÷": "divisé par", "≈": "environ", "<": "inférieur à",
           ">": "supérieur à", "≤": "inférieur ou égal à", "≥": "supérieur ou égal à", "→": "vers", "#": "dièse", "€": "euros",
           "$": "dollars", "%": "pour cent", "/": "sur", "_": " ", "*": " ", "|": ",", "\\": " ", "~": "environ"}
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


def date(day, month, year):
    if not (1 <= int(day) <= 31 and 1 <= int(month) <= 12):
        return None
    said = "premier" if int(day) == 1 else words(str(int(day)))
    return f"{said} {MONTHS[int(month) - 1]}" + (f" {words(year if len(year) == 4 else '20' + year)}" if year else "")


def fraction(match):
    """2/3 is a part, but 3/10 may be a mark and 24/7 is neither."""
    top, bottom = int(match[1]), int(match[2])
    if bottom not in FRACTIONS or not 0 < top < bottom:
        return f"{words(match[1])} sur {words(match[2])}"
    name = FRACTIONS[bottom]
    return f"{words(match[1])} {name}{'s' if top > 1 and not name.endswith('s') else ''}"


def unit(match):
    """The number stays for the rules that follow, except for 1, which has a gender."""
    count, name = match[1].strip(), UNITS[match[2]]
    several = not re.fullmatch(r"[01](?:[.,]\d+)?", count)
    said = " ".join(f"{word}s" if several and not word.endswith("z") else word for word in name.split())
    said += f" {'par' if match[3] != 'h' else ''} {PER[match[3]]}" if match[3] else ""
    return f"une {said}" if count == "1" and name in FEMININE else f"{count} {said}"


def address(match):
    """An email or web address."""
    text = re.sub(r"^https?://(www\.)?", "", match[0]).rstrip("/")
    for symbol, said in {"@": "arobase", ".": "point", "/": "slash", "-": "tiret", "_": "tiret bas"}.items():
        text = text.replace(symbol, f" {said} ")
    return re.sub(r"[?&#=%:~+]", " ", text)


def century(match):
    values = [ROMAN[letter] for letter in match[1]]
    number = sum(-value if value < following else value for value, following in zip(values, values[1:] + [0]))
    return "premier" if number == 1 else num2words(number, lang="fr", to="ordinal")


UNIT_NAMES = "|".join(sorted(map(re.escape, UNITS), key=len, reverse=True))
PER_NAMES = "|".join(sorted(map(re.escape, PER), key=len, reverse=True))
RULES = [
    (r"https?://[^\s,;!?»)]*[\w/]|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|\b(?:[\w-]+\.)+(?:fr|com|org|net|io|eu|dev|ai)\b(?:/[\w/.-]*\w)?", address),
    (r"\b(\d{4})-(\d\d)-(\d\d)\b", lambda match: date(match[3], match[2], match[1]) or match[0]),
    (r"\b(\d\d?)/(\d\d?)/(\d{4}|\d\d)\b", lambda match: date(match[1], match[2], match[3]) or match[0]),
    (r"\b(\d\d)/(0\d|1[0-2])\b", lambda match: date(match[1], match[2], None) or match[0]),
    (r"\b(\d+)/(\d+)\b", fraction),
    (r"\b([XVI]+)(?:e|ème|er)(?= siècles?\b)", century),
    (r"\b[nN]°\s?(?=\d)", "numéro "),
    (r"(?<=\d)\s?€/", " euros par "),
    (r"\d+(?:\.\d+){2,}", lambda match: match[0].replace(".", " point ")),  # versions, like 1.37.4
    (r"\b(\d{1,2}) ?[hH](?: ?([0-5]\d))?\b", time),
    (r"\b([01]?\d|2[0-3]):([0-5]\d)\b", time),
    (rf"(?<![\d.,])({NUMBER})(?:[.,](\d{{1,2}}))?{SPACE}?(€|\$|(?:euros?|dollars?)\b)", price),
    (rf"([$€])({NUMBER})(?:[.,](\d{{1,2}}))?", lambda match: price((None, match[2], match[3], match[1]))),
    (rf"(?<![\w.,])(\d[\d\u00a0\u202f ]*(?:[.,]\d+)?){SPACE}?({UNIT_NAMES})(?:/({PER_NAMES}))?(?![\w²'’])", unit),
    (r"\b(\d+)(ers?|res?|ères?|es?|èmes?|nds?|ndes?)\b", ordinal),
    (rf"(?<=\d){SPACE}?%", " pour cent"),
    (rf"(?<=\d){SPACE}?°C?\b", " degrés"),
    (r"(?<=\d)°", " degrés"),
    (r"(?<![\w.,])[-−](?=\d)", "moins "),
    (rf"(?<![\d.,])({NUMBER})[.,](\d+)(?![\d]|[.,]\d)", decimal),
    (r"(?<=\d)\s?[–-]\s?(?=\d)", " à "),
    (NUMBER, lambda match: f" {words(match[0])} "),
]


def only_words(text):
    for pattern, replacement in RULES:
        text = re.sub(pattern, replacement, text)
    text = re.sub("|".join(map(re.escape, SYMBOLS)), lambda match: f" {SYMBOLS[match[0]]} ", text)
    return re.sub(r"\s+([.,…)])", r"\1", re.sub(r"[ \t\u00a0\u202f]+", " ", text)).strip()
