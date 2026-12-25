import json
import re
from urllib.parse import urlparse

from .common import SourceError, from_timestamp, get, make_job, slug

FALLBACK_ROLES = {
    "full stack": "full-stack-engineer",
    "fullstack": "full-stack-engineer",
    "backend": "backend-engineer",
    "back end": "backend-engineer",
    "frontend": "frontend-engineer",
    "front end": "frontend-engineer",
    "devops": "devops-engineer",
    "data scien": "data-scientist",
    "data engineer": "data-engineer",
    "machine learning": "machine-learning-engineer",
    "android": "android-developer",
    "ios": "ios-developer",
    "mobile": "mobile-engineer",
    "qa": "qa-engineer",
    "product manager": "product-manager",
}


def role_slugs(keyword):
    slugs = [slug(keyword)]
    lower = keyword.lower()
    for words, role in FALLBACK_ROLES.items():
        if words in lower and role not in slugs:
            slugs.append(role)
    if "software-engineer" not in slugs:
        slugs.append("software-engineer")
    return slugs


def parse_page(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return []
    data = json.loads(m.group(1))
    state = (data.get("props", {}).get("pageProps", {}).get("apolloState") or {}).get("data") or {}

    company_for_job = {}
    for key, value in state.items():
        if key.startswith("StartupResult"):
            for ref in value.get("highlightedJobListings") or []:
                company_for_job[ref.get("__ref")] = value.get("name", "")

    jobs = []
    for key, value in state.items():
        if not key.startswith("JobListingSearchResult"):
            continue
        job_id = value.get("id")
        title = value.get("title") or ""
        locations = value.get("locationNames") or []
        if value.get("remote"):
            locations = locations + ["Remote"]
        jobs.append(make_job(
            source="Wellfound",
            title=title,
            company=company_for_job.get(key, ""),
            location=", ".join(locations),
            url=f"https://wellfound.com/jobs/{job_id}-{slug(title)}",
            posted=from_timestamp(value.get("liveStartAt")),
            description=f"{title} {value.get('primaryRoleTitle') or ''}",
            min_exp=value.get("yearsExperienceMin"),
            max_exp=value.get("yearsExperienceMax"),
            remote=bool(value.get("remote")),
            job_id=job_id,
        ))
    return jobs


def fetch(source, query):
    url = source.get("url") or ""
    if re.search(r"wellfound\.com/role/", url):
        pages = [url]
    else:
        pages = []
        india = any("india" in l.lower() for l in query["locations"]) or not query["locations"]
        for keyword in query["keywords"]:
            for role in role_slugs(keyword)[:2]:
                if india:
                    pages.append(f"https://wellfound.com/role/l/{role}/india")
                if query["include_remote"]:
                    pages.append(f"https://wellfound.com/role/r/{role}")
                if not india and not query["include_remote"]:
                    pages.append(f"https://wellfound.com/role/{role}")

    jobs, errors, seen = [], [], set()
    for page_url in dict.fromkeys(pages):
        if urlparse(page_url).path in seen:
            continue
        seen.add(urlparse(page_url).path)
        try:
            jobs.extend(parse_page(get(page_url, want="text", retries=1)))
        except SourceError as e:
            errors.append(str(e))
        except ValueError:
            errors.append("could not read page data")
    if not jobs and errors:
        raise SourceError(errors[0])
    return jobs
