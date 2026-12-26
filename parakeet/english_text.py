"""Writes what Pocket TTS often misreads in English in words: prices and dates in digits."""
import re

from num2words import num2words

CURRENCIES = {"$": ("dollar", "cent"), "€": ("euro", "cent"), "£": ("pound", "penny")}
MONTHS = "January February March April May June July August September October November December".split()


def amount(count, name):
    if int(count) == 1:
        return f"one {name}"
    return f"{num2words(int(count))} {'pence' if name == 'penny' else name + 's'}"


def price(match):
    whole, cents = match[2].replace(",", ""), match[3]
    unit, part = CURRENCIES[match[1]]
    if match[4]:  # $2.5 million
        return f"{num2words(float(f'{whole}.{cents}') if cents else int(whole))} {match[4]} {unit}s"
    if not cents or not int(cents):
        return amount(whole, unit)
    cents = cents.ljust(2, "0")
    return amount(cents, part) if int(whole) == 0 else f"{amount(whole, unit)} and {amount(cents, part)}"


def date(match):
    month, day = int(match[1]), int(match[2])
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return match[0]
    return f"{MONTHS[month - 1]} {num2words(day, to='ordinal')}, {num2words(int(match[3]), to='year')}"


def only_words(text):
    text = re.sub(r"([$€£])(\d+(?:,\d{3})*)(?:\.(\d{1,2}))?(?!\d)(?: (thousand|million|billion|trillion)\b)?", price, text)
    text = re.sub(r"\b(\d{4})-(\d\d)-(\d\d)\b", lambda match: f"{match[2]}/{match[3]}/{match[1]}", text)
    return re.sub(r"\b(\d\d?)/(\d\d?)/(\d{4})\b", date, text)
