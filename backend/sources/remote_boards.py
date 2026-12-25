import xml.etree.ElementTree as ET

from text_utils import clean_html
from .common import from_iso, from_rss_date, from_timestamp, get, make_job


def fetch_remotive(source, query):
    jobs = []
    for keyword in query["keywords"]:
        data = get("https://remotive.com/api/remote-jobs", params={"search": keyword, "limit": 100})
        for item in data.get("jobs") or []:
            jobs.append(make_job(
                source="Remotive",
                title=item.get("title"),
                company=item.get("company_name"),
                location=item.get("candidate_required_location") or "Remote",
                url=item.get("url"),
                posted=from_iso(item.get("publication_date")),
                description=clean_html(item.get("description")),
                tags=item.get("tags") or [],
                remote=True,
                job_id=item.get("id"),
            ))
    return jobs


def fetch_remoteok(source, query):
    data = get("https://remoteok.com/api")
    jobs = []
    for item in data[1:] if isinstance(data, list) else []:
        jobs.append(make_job(
            source="RemoteOK",
            title=item.get("position"),
            company=item.get("company"),
            location=item.get("location") or "Remote",
            url=item.get("url") or item.get("apply_url"),
            posted=from_iso(item.get("date")) or from_timestamp(item.get("epoch")),
            description=clean_html(item.get("description")),
            tags=item.get("tags") or [],
            remote=True,
            job_id=item.get("id"),
        ))
    return jobs


def fetch_himalayas(source, query):
    jobs = []
    for keyword in query["keywords"][:3]:
        data = get("https://himalayas.app/jobs/api/search", params={"q": keyword, "sort": "recent"})
        for item in data.get("jobs") or []:
            restrictions = item.get("locationRestrictions") or []
            jobs.append(make_job(
                source="Himalayas",
                title=item.get("title"),
                company=item.get("companyName"),
                location=", ".join(restrictions) if restrictions else "Worldwide",
                url=item.get("applicationLink") or item.get("guid"),
                posted=from_timestamp(item.get("pubDate")),
                description=clean_html(item.get("description") or item.get("excerpt")),
                tags=item.get("categories") or [],
                remote=True,
                job_id=item.get("guid"),
            ))
    return jobs


def fetch_jobicy(source, query):
    jobs = []
    for keyword in query["keywords"][:3]:
        data = get("https://jobicy.com/api/v2/remote-jobs", params={"count": 50, "tag": keyword})
        for item in data.get("jobs") or []:
            jobs.append(make_job(
                source="Jobicy",
                title=item.get("jobTitle"),
                company=item.get("companyName"),
                location=item.get("jobGeo") or "Remote",
                url=item.get("url"),
                posted=from_iso(item.get("pubDate")),
                description=clean_html(item.get("jobDescription") or item.get("jobExcerpt")),
                tags=item.get("jobIndustry") or [],
                remote=True,
                job_id=item.get("id"),
            ))
    return jobs


def parse_rss(xml_text, source_name, remote=False):
    root = ET.fromstring(xml_text.encode("utf-8"))
    jobs = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        company = ""
        if ": " in title:
            company, title = title.split(": ", 1)
        location = item.findtext("region") or item.findtext("location") or ("Remote" if remote else "")
        jobs.append(make_job(
            source=source_name,
            title=title,
            company=company,
            location=location,
            url=(item.findtext("link") or "").strip(),
            posted=from_rss_date(item.findtext("pubDate")),
            description=clean_html(item.findtext("description")),
            remote=remote,
        ))
    return jobs


def fetch_weworkremotely(source, query):
    feeds = [
        "https://weworkremotely.com/categories/remote-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-front-end-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
    ]
    jobs = []
    for feed in feeds:
        try:
            jobs.extend(parse_rss(get(feed, want="text", retries=1), "We Work Remotely", remote=True))
        except Exception:
            continue
    return jobs
