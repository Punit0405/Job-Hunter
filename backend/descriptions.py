"""Finds the full job description for one job, when the user asks for a resume for it."""
import json
import re

from bs4 import BeautifulSoup

from sources.common import SourceError, get
from text_utils import clean_html

MIN_LENGTH = 300  # Shorter texts are a title, a tag list or an excerpt, not a description.


def from_linkedin(url):
    m = re.search(r"/jobs/view/(?:[^/?]*-)?(\d+)", url)
    if not m:
        return ""
    html = get(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{m.group(1)}", want="text", retries=1)
    block = BeautifulSoup(html, "html.parser").select_one(".show-more-less-html__markup, .description__text")
    return clean_html(str(block)) if block else ""


def from_hirist(url):
    m = re.search(r"-(\d+)(?:[/?#]|$)", url)
    if not m:
        return ""
    data = get("https://gladiator.hirist.tech/job/detail", params={"jobcode": m.group(1)}, retries=1)
    data = data.get("data") or data
    text = clean_html(data.get("introText"))
    required = [t["name"] for t in data.get("tags") or [] if t.get("isMandatory") and t.get("name")]
    if text and required:
        text += "\nRequired skills: " + ", ".join(required)
    return text


def from_page(url):
    """Most job pages describe the job in schema.org JobPosting data."""
    soup = BeautifulSoup(get(url, want="text", retries=1), "html.parser")
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "", strict=False)
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for item in items:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                # Some sites escape the HTML inside the JSON, so it is cleaned twice.
                return clean_html(clean_html(item.get("description")))
    return ""


def find_description(job):
    """Returns (text, where it came from). The text is empty when the site does not give it."""
    saved = job.get("description") or ""
    if len(saved) >= MIN_LENGTH:
        return saved, "saved"
    url = job.get("url") or ""
    fetch = {"LinkedIn": from_linkedin, "Hirist": from_hirist}.get(job.get("source"), from_page)
    try:
        text = fetch(url)
    except SourceError as e:
        return "", "closed" if str(e) in ("HTTP 404", "HTTP 410") else ""
    return (text, "page") if len(text) >= MIN_LENGTH else ("", "")
