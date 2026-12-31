"""Talks to the CVMaker app, which picks a profile, tailors it to a job and makes the PDF."""
import os

import requests

URL = os.environ.get("CVMAKER_URL", "http://127.0.0.1:3000").rstrip("/")

_session = requests.Session()
_session.trust_env = False  # CVMaker is local, so a company proxy must not be used.
if os.environ.get("APP_PASSWORD"):
    _session.auth = (os.environ.get("APP_USER") or "admin", os.environ["APP_PASSWORD"])


class CVMakerError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def _call(method, path, body=None, timeout=30):
    try:
        response = _session.request(method, URL + path, json=body, timeout=timeout)
    except requests.Timeout:
        raise CVMakerError("CVMaker took too long to answer. Try again.", 504)
    except requests.RequestException:
        raise CVMakerError(f"CVMaker is not running at {URL}. Start both apps with ./start-all.sh", 503)
    if response.ok:
        return response
    try:
        message = response.json().get("error")
    except ValueError:
        message = ""
    if response.status_code == 401:
        message = "CVMaker needs a password. Set APP_USER and APP_PASSWORD before starting Job Hunter."
    elif response.status_code == 404 and path == "/api/match":
        message = "This CVMaker is an older version without job matching. Update the CVMaker folder and restart."
    raise CVMakerError(message or f"CVMaker error {response.status_code}",
                       response.status_code if response.status_code in (400, 404) else 502)


def _find(kind, item_id):
    if not item_id:
        return None
    try:
        return _call("GET", f"/api/{kind}/{item_id}").json()
    except CVMakerError as e:
        if e.status == 404:  # Deleted in CVMaker.
            return None
        raise


def match(title, text, known=(), confirmed=(), skip=(), extra=(), ai=False):
    body = {"title": title, "text": text, "known": list(known), "confirmed": list(confirmed),
            "skip": list(skip), "extra": list(extra), "ai": ai}
    return _call("POST", "/api/match", body, 240 if ai else 30).json()


def pdf(data, settings, filename):
    return _call("POST", "/api/pdf", {"data": data, "settings": settings, "filename": filename}, 90).content


def find_resume(resume_id):
    return _find("resumes", resume_id)


def create_resume(job, text, match, job_id=""):
    """Saves the tailored resume and its job in CVMaker, so it can be edited there."""
    body = {"title": job["title"], "company": job["company"], "url": job["url"], "text": text,
            "extra": match["extra"]}
    if _find("jobs", job_id):
        _call("PUT", f"/api/jobs/{job_id}", body)
    else:
        job_id = _call("POST", "/api/jobs", body).json()["id"]
    resume = _call("POST", "/api/resumes", {
        "name": f"{job['company']} - {job['title']}", "profileId": match["profile"]["id"], "jobId": job_id,
        "data": match["data"], "settings": match["settings"]}).json()
    return {"resume": resume["id"], "job": job_id}


def editor_url(resume_id):
    return f"{URL.replace('127.0.0.1', 'localhost')}/#/resume/{resume_id}"
