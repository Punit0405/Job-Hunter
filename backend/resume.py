import io
import re
from collections import Counter
from datetime import datetime

from skills import SKILLS, TITLES
from text_utils import find_skills, has_term, normalize


def read_resume_text(filename, content):
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if name.endswith(".docx"):
        import docx
        document = docx.Document(io.BytesIO(content))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    if name.endswith(".txt") or name.endswith(".md"):
        return content.decode("utf-8", errors="replace")
    raise ValueError("Please upload a PDF, DOCX or TXT resume.")


def count_skill_mentions(text, skill):
    norm = normalize(text)
    total = 0
    for term in [skill] + SKILLS.get(skill, []):
        term_norm = normalize(term).strip()
        if term_norm:
            total += len(re.findall(r"(?<![a-z0-9+#])" + re.escape(term_norm) + r"(?![a-z0-9+#])", norm))
    return total


def guess_experience_years(text):
    explicit = []
    for m in re.finditer(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", text, re.I):
        around = text[max(0, m.start() - 60): m.end() + 60].lower()
        if "experience" in around or "exp" in around:
            value = float(m.group(1))
            if value <= 40:
                explicit.append(value)
    if explicit:
        return round(max(explicit))

    this_year = datetime.now().year
    starts = []
    range_pattern = re.compile(
        r"((?:19|20)\d{2})\s*(?:-|–|to)\s*((?:19|20)\d{2}|present|current|now|till date|today)", re.I)
    for m in range_pattern.finditer(text):
        start = int(m.group(1))
        if 1980 < start <= this_year:
            starts.append(start)
    if starts:
        return max(0, this_year - min(starts))
    return 0


def guess_titles(text):
    norm = normalize(text)
    found = [t for t in TITLES if has_term(norm, t)]
    found.sort(key=lambda t: norm.find(" " + normalize(t).strip() + " "))
    unique = []
    for title in found:
        if not any(title in other or other in title for other in unique):
            unique.append(title)
    return unique[:4]


ROLE_SKILLS = ["Python", "Java", "JavaScript", "TypeScript", "React", "Node.js", "Angular", "Vue",
               "Django", "Go", "PHP", ".NET", "Flutter", "Android", "iOS", "React Native", "Ruby on Rails"]


def build_keywords(titles, top_skills):
    keywords = [t.title() for t in titles[:3]]
    for skill in top_skills:
        if len(keywords) >= 4:
            break
        if skill not in ROLE_SKILLS:
            continue
        candidate = f"{skill} Developer"
        if candidate.lower() not in [k.lower() for k in keywords]:
            keywords.append(candidate)
    return keywords or ["Software Engineer"]


def guess_contact(text):
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    phone = re.search(r"(\+?\d[\d\s-]{8,14}\d)", text)
    linkedin = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?", text, re.I)
    name = ""
    for line in text.splitlines():
        line = line.strip()
        if 3 <= len(line) <= 40 and not re.search(r"[\d@|:/]", line) and len(line.split()) <= 4:
            name = line.title() if line.isupper() else line
            break
    return {
        "name": name,
        "email": email.group(0) if email else "",
        "phone": re.sub(r"\s+", " ", phone.group(1)).strip() if phone else "",
        "linkedin": linkedin.group(0) if linkedin else "",
    }


def build_profile(filename, content):
    text = read_resume_text(filename, content)
    if len(text.strip()) < 50:
        raise ValueError("Could not read text from this resume. If it is a scanned PDF, upload a DOCX or TXT version.")
    skills = find_skills(text)
    counts = Counter({s: count_skill_mentions(text, s) for s in skills})
    ordered_skills = [s for s, _ in counts.most_common()]
    titles = guess_titles(text)
    return {
        "file_name": filename,
        "text": text,
        "skills": ordered_skills,
        "experience_years": guess_experience_years(text),
        "titles": titles,
        "keywords": build_keywords(titles, ordered_skills),
        "contact": guess_contact(text),
    }
