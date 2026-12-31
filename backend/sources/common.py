import hashlib
import re
import time
from datetime import datetime, timedelta, timezone

import requests

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
TIMEOUT = 20


class SourceError(Exception):
    pass


def get(url, params=None, headers=None, want="json", retries=2):
    all_headers = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
    all_headers.update(headers or {})
    last_error = None
    for attempt in range(retries + 1):
        try:
            response = requests.get(url, params=params, headers=all_headers, timeout=TIMEOUT)
        except requests.RequestException as e:
            last_error = f"network error: {e.__class__.__name__}"
            time.sleep(1.5 * (attempt + 1))
            continue
        if response.status_code == 200:
            if want == "json":
                try:
                    return response.json()
                except ValueError:
                    raise SourceError("site returned a page instead of data (it may be blocking scripts)")
            return response.text
        if response.status_code == 429:
            last_error = "site is rate limiting, try again in a few minutes"
            time.sleep(3 * (attempt + 1))
            continue
        if response.status_code in (400, 401, 403, 404, 406, 410):
            raise SourceError(f"HTTP {response.status_code}")
        last_error = f"HTTP {response.status_code}"
        time.sleep(1.5 * (attempt + 1))
    raise SourceError(last_error or "could not reach site")


def now_utc():
    return datetime.now(timezone.utc)


def from_timestamp(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if value > 10_000_000_000:
        value = value / 1000
    return datetime.fromtimestamp(value, timezone.utc)


def from_iso(value):
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    for candidate in (text, text[:19], text[:10]):
        try:
            parsed = datetime.fromisoformat(candidate)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed
        except ValueError:
            continue
    return None


def from_rss_date(value):
    from email.utils import parsedate_to_datetime
    try:
        parsed = parsedate_to_datetime(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return from_iso(value)


def from_relative(text):
    if not text:
        return None
    text = text.lower()
    if "just" in text or "today" in text or "hour" in text or "minute" in text:
        return now_utc()
    m = re.search(r"(\d+)\+?\s*(day|week|month)", text)
    if not m:
        return None
    n = int(m.group(1))
    days = {"day": 1, "week": 7, "month": 30}[m.group(2)] * n
    return now_utc() - timedelta(days=days)


def make_job(source, title, company, url, location="", posted=None, description="",
             tags=None, min_exp=None, max_exp=None, remote=False, job_id=None, company_domain=None):
    url = (url or "").strip()
    key_base = f"{source}|{job_id}" if job_id else (url or f"{source}|{title}|{company}")
    return {
        "key": hashlib.md5(key_base.encode("utf-8")).hexdigest()[:16],
        "source": source,
        "title": (title or "").strip(),
        "company": (company or "").strip() or "Unknown company",
        "location": (location or "").strip(),
        "url": url,
        "posted_at": posted.isoformat() if posted else None,
        "description": (description or "")[:20000],
        "tags": tags or [],
        "min_exp": min_exp,
        "max_exp": max_exp,
        "remote": bool(remote),
        "company_domain": company_domain or "",
    }


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
