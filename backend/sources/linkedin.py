import time
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from .common import SourceError, from_iso, from_relative, get, make_job

GUEST_API = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"


def keywords_from_url(url):
    params = parse_qs(urlparse(url or "").query)
    keywords = params.get("keywords", [""])[0].strip()
    location = params.get("location", [""])[0].strip()
    return keywords, location


def parse_cards(html):
    soup = BeautifulSoup(html, "html.parser")
    jobs = []
    for card in soup.select("div.base-search-card, div.job-search-card"):
        title_el = card.select_one(".base-search-card__title")
        company_el = card.select_one(".base-search-card__subtitle")
        location_el = card.select_one(".job-search-card__location")
        link_el = card.select_one("a.base-card__full-link")
        time_el = card.select_one("time")
        if not title_el or not link_el:
            continue
        urn = card.get("data-entity-urn", "")
        job_id = urn.split(":")[-1] if urn else None
        url = link_el.get("href", "").split("?")[0]
        if job_id:
            url = f"https://www.linkedin.com/jobs/view/{job_id}/"
        posted = None
        if time_el is not None:
            posted = from_iso(time_el.get("datetime")) or from_relative(time_el.get_text())
        jobs.append(make_job(
            source="LinkedIn",
            title=title_el.get_text(" ", strip=True),
            company=company_el.get_text(" ", strip=True) if company_el else "",
            location=location_el.get_text(" ", strip=True) if location_el else "",
            url=url,
            posted=posted,
            job_id=job_id,
        ))
    return jobs


def search_one(keyword, location, days, max_pages, remote_only=False):
    jobs = []
    for page in range(max_pages):
        params = {
            "keywords": keyword,
            "location": location,
            "f_TPR": f"r{days * 86400}",
            "start": page * 10,
        }
        if remote_only:
            params["f_WT"] = "2"
        html = get(GUEST_API, params=params, want="text")
        page_jobs = parse_cards(html)
        if not page_jobs:
            break
        jobs.extend(page_jobs)
        time.sleep(1.2)
    return jobs


def fetch(source, query):
    url_keyword, url_location = keywords_from_url(source.get("url"))
    keywords = [url_keyword] if url_keyword else query["keywords"]
    locations = [url_location] if url_location else (query["locations"] or ["India"])

    searches = [(k, loc, False) for k in keywords for loc in locations]
    if query["include_remote"] and not url_location:
        searches += [(k, "Worldwide", True) for k in keywords[:2]]

    jobs, errors = [], []
    for keyword, location, remote_only in searches[:10]:
        try:
            jobs.extend(search_one(keyword, location, query["days"], query["max_pages"], remote_only))
        except SourceError as e:
            errors.append(str(e))
            if "rate limiting" in str(e):
                break
    if not jobs and errors:
        raise SourceError(errors[0])
    return jobs
