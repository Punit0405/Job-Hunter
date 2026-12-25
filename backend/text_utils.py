import html
import re

from skills import SKILLS


def clean_html(raw):
    if not raw:
        return ""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def normalize(text):
    return " " + re.sub(r"[^a-z0-9+#./]+", " ", (text or "").lower()) + " "


def has_term(normalized_text, term):
    term = normalize(term).strip()
    if not term:
        return False
    pattern = r"(?<![a-z0-9+#])" + re.escape(term) + r"(?![a-z0-9+#])"
    return re.search(pattern, normalized_text) is not None


def find_skills(text, only=None):
    norm = normalize(text)
    found = []
    for skill, aliases in SKILLS.items():
        if only is not None and skill not in only:
            continue
        if has_term(norm, skill) or any(has_term(norm, a) for a in aliases):
            found.append(skill)
    return found


def find_custom_skills(text, skills):
    norm = normalize(text)
    found = []
    for skill in skills:
        aliases = SKILLS.get(skill, [])
        if has_term(norm, skill) or any(has_term(norm, a) for a in aliases):
            found.append(skill)
    return found


NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10}

YEARS_PATTERN = re.compile(
    r"(\d{1,2})\s*(?:\+|plus)?\s*(?:(?:-|–|to)\s*(\d{1,2})\s*\+?\s*)?(?:years?|yrs?)", re.I)


def experience_range(text):
    if not text:
        return None, None
    text = re.sub(r"\b(%s)\b" % "|".join(NUMBER_WORDS),
                  lambda m: str(NUMBER_WORDS[m.group(1).lower()]), text, flags=re.I)
    mins, maxs = [], []
    for m in YEARS_PATTERN.finditer(text):
        around = text[max(0, m.start() - 50): m.end() + 60].lower()
        if not re.search(r"experience|exp\b|working|industry|professional", around):
            continue
        low = int(m.group(1))
        high = int(m.group(2)) if m.group(2) else None
        if low > 25:
            continue
        mins.append(low)
        if high:
            maxs.append(high)
    if not mins:
        return None, None
    return min(mins), (max(maxs) if maxs else None)
