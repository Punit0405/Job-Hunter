import re
from urllib.parse import unquote, urlparse

from .common import SourceError, from_timestamp, get, make_job

API = "https://gladiator.hirist.tech/job/search"
ALLOWED_DAYS = [1, 3, 7, 15, 30]


def keyword_from_url(url):
    path = urlparse(url or "").path
    m = re.search(r"/search/([^/?]+)", path)
    if not m:
        return ""
    return unquote(m.group(1)).replace("-", " ").strip()


def fetch(source, query):
    url_keyword = keyword_from_url(source.get("url"))
    keywords = [url_keyword] if url_keyword else query["keywords"]
    posting = next((d for d in ALLOWED_DAYS if d >= query["days"]), 30)

    jobs, errors = [], []
    for keyword in keywords:
        for page in range(query["max_pages"]):
            params = {"query": keyword, "pageNo": page, "size": 50, "posting": posting}
            try:
                data = get(API, params=params)
            except SourceError as e:
                errors.append(str(e))
                break
            items = data.get("data") or []
            for item in items:
                company = (item.get("companyData") or {}).get("companyName") or item.get("creatorDomainName")
                locations = ", ".join(l.get("name", "") for l in (item.get("locations") or []))
                tags = [t.get("name", "") for t in (item.get("tags") or []) if t.get("name")]
                jobs.append(make_job(
                    source="Hirist",
                    title=item.get("title") or item.get("jobdesignation"),
                    company=company,
                    location=locations,
                    url=item.get("jobDetailUrl"),
                    posted=from_timestamp(item.get("createdTimeMs")),
                    description=" ".join(tags),
                    tags=tags,
                    min_exp=item.get("min"),
                    max_exp=item.get("max"),
                    remote=bool(item.get("workFromHome")),
                    job_id=item.get("id"),
                    company_domain=item.get("creatorDomainName"),
                ))
            if not data.get("hasMore") or not items:
                break
    if not jobs and errors:
        raise SourceError(errors[0])
    return jobs
