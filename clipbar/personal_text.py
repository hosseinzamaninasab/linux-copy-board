"""Local Persian/German text utilities. No network or clipboard access."""
import re, unicodedata

ARABIC_MARKS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
LETTERS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه", "ـ": ""})

def persian_cleanup(text):
    # Do not strip combining accents from German or other Latin scripts.
    return ARABIC_MARKS.sub("", text.translate(LETTERS))

def latin_digits(text):
    return text.translate(DIGITS)

def persian_digits(text):
    return latin_digits(text).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def search_key(text):
    v = unicodedata.normalize("NFKC", str(text or ""))
    return " ".join(latin_digits(persian_cleanup(v)).replace("\u200c", " ").casefold().split())

def bullets(text):
    return "\n".join("• " + line.strip() for line in text.splitlines() if line.strip())
