import html
import re

from skills import SKILLS


BLOCK_TAG = re.compile(r"<(?:/?(?:p|div|ul|ol|li|h[1-6]|tr|section)\b[^>]*|br\s*/?)>", re.I)


def clean_html(raw):
    """HTML to text, one line per paragraph or list item. CVMaker needs the lines to tell
    required skills from nice-to-have ones."""
    if not raw:
        return ""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    if BLOCK_TAG.search(text):
        text = BLOCK_TAG.sub("\n", re.sub(r"\s+", " ", text))
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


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
