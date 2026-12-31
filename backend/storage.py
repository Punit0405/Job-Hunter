import json
import os
import threading
from datetime import datetime, timezone

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
STORE_FILE = os.path.join(DATA_DIR, "store.json")
RESULTS_FILE = os.path.join(DATA_DIR, "last_results.json")

_lock = threading.Lock()

DEFAULT_SOURCES = [
    {"id": "linkedin", "name": "LinkedIn", "type": "linkedin", "url": "https://www.linkedin.com/jobs/search", "enabled": True},
    {"id": "hirist", "name": "Hirist", "type": "hirist", "url": "https://www.hirist.tech", "enabled": True},
    {"id": "wellfound", "name": "Wellfound", "type": "wellfound", "url": "https://wellfound.com/jobs", "enabled": True},
    {"id": "remotive", "name": "Remotive (remote)", "type": "remotive", "url": "https://remotive.com", "enabled": True},
    {"id": "remoteok", "name": "RemoteOK (remote)", "type": "remoteok", "url": "https://remoteok.com", "enabled": True},
    {"id": "himalayas", "name": "Himalayas (remote)", "type": "himalayas", "url": "https://himalayas.app/jobs", "enabled": True},
    {"id": "jobicy", "name": "Jobicy (remote)", "type": "jobicy", "url": "https://jobicy.com", "enabled": True},
    {"id": "weworkremotely", "name": "We Work Remotely", "type": "weworkremotely", "url": "https://weworkremotely.com", "enabled": True},
    {"id": "naukri", "name": "Naukri", "type": "naukri", "url": "https://www.naukri.com", "enabled": True},
    {"id": "indeed", "name": "Indeed India", "type": "indeed", "url": "https://in.indeed.com", "enabled": True},
    {"id": "foundit", "name": "Foundit", "type": "foundit", "url": "https://www.foundit.in", "enabled": True},
    {"id": "instahyre", "name": "Instahyre", "type": "instahyre", "url": "https://www.instahyre.com", "enabled": False},
    {"id": "cutshort", "name": "Cutshort", "type": "cutshort", "url": "https://cutshort.io", "enabled": False},
]

DEFAULT_SETTINGS = {
    "days": 3,
    "locations": ["India"],
    "include_remote": True,
    "min_score": 40,
    "max_pages": 3,
    "exclude_words": ["intern", "internship", "sales", "director", "vp "],
}

DEFAULT_STORE = {
    "settings": DEFAULT_SETTINGS,
    "sources": DEFAULT_SOURCES,
    "profile": None,
    "blacklist_jobs": {},
    "blacklist_companies": [],
    "applied": {},
    "referral": {"college": "", "apollo_api_key": ""},
    "confirmed_skills": [],
    "cvmaker_resumes": {},
}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def _read(path, default):
    if not os.path.exists(path):
        return json.loads(json.dumps(default))
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return json.loads(json.dumps(default))


def _write(path, data):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def load_store():
    with _lock:
        store = _read(STORE_FILE, DEFAULT_STORE)
    for key, value in DEFAULT_STORE.items():
        store.setdefault(key, json.loads(json.dumps(value)))
    for key, value in DEFAULT_SETTINGS.items():
        store["settings"].setdefault(key, value)
    return store


def save_store(store):
    with _lock:
        _write(STORE_FILE, store)


def load_results():
    with _lock:
        return _read(RESULTS_FILE, {"jobs": [], "statuses": [], "quick_links": [], "searched_at": None})


def save_results(results):
    with _lock:
        _write(RESULTS_FILE, results)


def save_description(key, text):
    with _lock:
        results = _read(RESULTS_FILE, {"jobs": []})
        for job in results.get("jobs", []):
            if job["key"] == key:
                job["description"] = text
        _write(RESULTS_FILE, results)
