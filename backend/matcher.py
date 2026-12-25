import re
from datetime import datetime, timedelta, timezone

from skills import INDIA_CITIES, REMOTE_OK_WORDS
from text_utils import experience_range, find_custom_skills, has_term, normalize


def to_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def is_recent(job, days):
    if not job.get("posted_at"):
        return True
    posted = datetime.fromisoformat(job["posted_at"])
    return posted >= datetime.now(timezone.utc) - timedelta(days=days, hours=12)


def location_ok(job, locations, include_remote):
    if not locations:
        return True
    place = normalize(job.get("location"))
    if not place.strip():
        return True
    looks_remote = job.get("remote") or has_term(place, "remote")
    wants_india = any("india" in l.lower() for l in locations)
    for wanted in locations:
        if has_term(place, wanted):
            return True
    if wants_india and any(has_term(place, city) for city in INDIA_CITIES):
        return True
    if include_remote and looks_remote:
        if job.get("source") in ("LinkedIn",):
            return True
        return any(has_term(place, word) for word in REMOTE_OK_WORDS)
    return False


GENERIC_WORDS = {"developer", "engineer", "senior", "sr", "jr", "junior", "js", "the", "and", "of"}


def title_score(title, phrases):
    norm_title = normalize(title)
    best = 0
    for phrase in phrases:
        if has_term(norm_title, phrase):
            return 40
        words = [w for w in normalize(phrase).split() if w not in GENERIC_WORDS]
        hits = sum(1 for w in words if has_term(norm_title, w))
        if words and hits == len(words):
            best = max(best, 30)
        elif hits:
            best = max(best, 15)
    return best


def experience_check(job, my_years):
    low, high = to_int(job.get("min_exp")), to_int(job.get("max_exp"))
    if low is None:
        low, high = experience_range(f"{job.get('title', '')} {job.get('description', '')}")
    if low is None:
        return 5, None
    label = f"{low}-{high} yrs" if high else f"{low}+ yrs"
    if low > my_years + 2:
        return -100, label
    if high is not None and my_years > high + 4:
        return -15, label
    return 10, label


def seniority_penalty(title, my_years):
    norm = normalize(title)
    if my_years < 4 and any(has_term(norm, w) for w in ("senior", "sr", "lead", "staff", "principal", "architect")):
        return -20
    if my_years >= 6 and any(has_term(norm, w) for w in ("junior", "jr", "fresher", "trainee", "intern")):
        return -25
    return 0


def score_job(job, profile, settings):
    title = job.get("title", "")
    text = " ".join([title, " ".join(job.get("tags") or []), job.get("description", "")])
    my_skills = profile.get("skills") or []
    my_years = to_int(profile.get("experience_years")) or 0

    norm_title = normalize(title)
    for word in settings.get("exclude_words") or []:
        if word.strip() and has_term(norm_title, word.strip()):
            return None

    matched = find_custom_skills(text, my_skills)
    title_points = title_score(title, (profile.get("keywords") or []) + (profile.get("titles") or []))

    has_details = len(job.get("description", "")) > len(title) + 40 or bool(job.get("tags"))
    if has_details:
        wanted = min(len(my_skills), 8) or 1
        skill_points = min(50, round(len(matched) / wanted * 50))
    else:
        skill_points = min(30, len(matched) * 12)
        if title_points >= 30:
            skill_points = max(skill_points, 20)

    exp_points, exp_label = experience_check(job, my_years)
    if exp_points <= -100:
        return None

    score = title_points + skill_points + exp_points + seniority_penalty(title, my_years)
    score = max(0, min(100, score))

    result = {k: v for k, v in job.items() if k != "description"}
    result["score"] = score
    result["matched_skills"] = matched[:10]
    result["experience"] = exp_label
    result["snippet"] = re.sub(r"\s+", " ", job.get("description", ""))[:280]
    return result


def dedupe(jobs):
    seen = {}
    for job in jobs:
        key = (normalize(job["title"]).strip(), normalize(job["company"]).strip())
        if key not in seen or job["score"] > seen[key]["score"]:
            seen[key] = job
    return list(seen.values())
