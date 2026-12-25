import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from text_utils import clean_html
from .common import SourceError, from_iso, from_timestamp, get, make_job
from .remote_boards import parse_rss


def board_slug(url):
    parts = [p for p in urlparse(url).path.split("/") if p]
    if not parts:
        raise SourceError("could not find the company name in this link")
    if parts[0] in ("embed", "v1", "boards") and len(parts) > 1:
        return parts[1] if parts[0] != "embed" else parts[-1]
    return parts[0]


def fetch_greenhouse(url):
    company = board_slug(url)
    data = get(f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs", params={"content": "true"})
    return [make_job(
        source=f"Greenhouse · {company}",
        title=item.get("title"),
        company=company.replace("-", " ").title(),
        location=(item.get("location") or {}).get("name", ""),
        url=item.get("absolute_url"),
        posted=from_iso(item.get("first_published") or item.get("updated_at")),
        description=clean_html(clean_html(item.get("content"))),
        job_id=item.get("id"),
    ) for item in data.get("jobs") or []]


def fetch_lever(url):
    company = board_slug(url)
    data = get(f"https://api.lever.co/v0/postings/{company}", params={"mode": "json"})
    jobs = []
    for item in data if isinstance(data, list) else []:
        categories = item.get("categories") or {}
        jobs.append(make_job(
            source=f"Lever · {company}",
            title=item.get("text"),
            company=company.replace("-", " ").title(),
            location=categories.get("location", ""),
            url=item.get("hostedUrl"),
            posted=from_timestamp(item.get("createdAt")),
            description=item.get("descriptionPlain") or "",
            remote=item.get("workplaceType") == "remote",
            job_id=item.get("id"),
        ))
    return jobs


def fetch_ashby(url):
    company = board_slug(url)
    data = get(f"https://api.ashbyhq.com/posting-api/job-board/{company}")
    jobs = []
    for item in data.get("jobs") or []:
        if item.get("isListed") is False:
            continue
        jobs.append(make_job(
            source=f"Ashby · {company}",
            title=item.get("title"),
            company=company.replace("-", " ").title(),
            location=item.get("location", "") + (", Remote" if item.get("isRemote") else ""),
            url=item.get("jobUrl"),
            posted=from_iso(item.get("publishedAt")),
            description=item.get("descriptionPlain") or "",
            remote=bool(item.get("isRemote")),
            job_id=item.get("id"),
        ))
    return jobs


def jobs_from_json_ld(html, page_url, source_name):
    soup = BeautifulSoup(html, "html.parser")
    jobs = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for item in items:
            if not isinstance(item, dict) or item.get("@type") != "JobPosting":
                continue
            org = item.get("hiringOrganization") or {}
            place = item.get("jobLocation") or {}
            if isinstance(place, list):
                place = place[0] if place else {}
            address = (place.get("address") or {}) if isinstance(place, dict) else {}
            location = ", ".join(str(address.get(k)) for k in ("addressLocality", "addressRegion", "addressCountry")
                                 if address.get(k) and isinstance(address.get(k), str))
            jobs.append(make_job(
                source=source_name,
                title=item.get("title"),
                company=org.get("name", "") if isinstance(org, dict) else str(org),
                location=location or ("Remote" if item.get("jobLocationType") == "TELECOMMUTE" else ""),
                url=item.get("url") or page_url,
                posted=from_iso(item.get("datePosted")),
                description=clean_html(item.get("description")),
                remote=item.get("jobLocationType") == "TELECOMMUTE",
            ))
    return jobs


def jobs_from_links(html, page_url, source_name):
    soup = BeautifulSoup(html, "html.parser")
    jobs = []
    for link in soup.find_all("a", href=True):
        text = link.get_text(" ", strip=True)
        href = urljoin(page_url, link["href"])
        if 8 <= len(text) <= 120 and re.search(r"/(job|jobs|careers|position|opening|vacanc)", href, re.I):
            if re.search(r"engineer|developer|architect|analyst|scientist|lead|manager|designer|tester|qa|sde",
                         text, re.I):
                jobs.append(make_job(source=source_name, title=text, company=urlparse(page_url).netloc,
                                     url=href))
    return jobs


def fetch_generic(url, name):
    text = get(url, want="text")
    head = text.lstrip()[:300].lower()
    if head.startswith("<?xml") or "<rss" in head or "<feed" in head:
        return parse_rss(text, name)
    jobs = jobs_from_json_ld(text, url, name)
    return jobs or jobs_from_links(text, url, name)


def fetch(source, query):
    url = source.get("url") or ""
    host = urlparse(url).netloc.lower()
    if "greenhouse.io" in host:
        return fetch_greenhouse(url)
    if "lever.co" in host:
        return fetch_lever(url)
    if "ashbyhq.com" in host:
        return fetch_ashby(url)
    return fetch_generic(url, source.get("name") or host)
