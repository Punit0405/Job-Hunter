import os
import re
import uuid
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import storage
from referrals import PEOPLE_GROUPS, apollo_people, build_links, guess_domain
from resume import build_profile
from search import is_hidden, run_search
from sources import detect_type

app = FastAPI(title="Job Hunter")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Settings(BaseModel):
    days: int = 3
    locations: List[str] = []
    include_remote: bool = True
    min_score: int = 40
    max_pages: int = 3
    exclude_words: List[str] = []


class Contact(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    linkedin: str = ""


class ProfileUpdate(BaseModel):
    skills: List[str]
    keywords: List[str]
    experience_years: int
    contact: Optional[Contact] = None


class ReferralSettings(BaseModel):
    college: str = ""
    apollo_api_key: Optional[str] = None


class ReferralQuery(BaseModel):
    company: str
    title: str = ""
    company_domain: str = ""


class ApolloQuery(BaseModel):
    company: str = ""
    domain: str
    group: str = "engineers"


class NewSource(BaseModel):
    url: str
    name: Optional[str] = None


class SourceToggle(BaseModel):
    enabled: bool


class HideJob(BaseModel):
    key: str
    title: str = ""
    company: str = ""
    url: str = ""


class Company(BaseModel):
    name: str


def public_profile(profile):
    if not profile:
        return None
    return {k: v for k, v in profile.items() if k != "text"}


def visible_results(store):
    results = storage.load_results()
    results["jobs"] = [j for j in results.get("jobs", []) if not is_hidden(j, store)]
    return results


@app.get("/api/state")
def get_state():
    store = storage.load_store()
    return {
        "settings": store["settings"],
        "sources": store["sources"],
        "profile": public_profile(store["profile"]),
        "blacklist_jobs": list(store["blacklist_jobs"].values()),
        "blacklist_companies": store["blacklist_companies"],
        "applied": list(store["applied"].values()),
        "results": visible_results(store),
        "referral": public_referral(store),
    }


def public_referral(store):
    referral = store["referral"]
    return {"college": referral.get("college", ""), "apollo_key_set": bool(referral.get("apollo_api_key"))}


@app.put("/api/referral-settings")
def update_referral_settings(settings: ReferralSettings):
    store = storage.load_store()
    store["referral"]["college"] = settings.college.strip()
    if settings.apollo_api_key is not None:
        store["referral"]["apollo_api_key"] = settings.apollo_api_key.strip()
    storage.save_store(store)
    return public_referral(store)


@app.post("/api/referrals")
def referral_links(query: ReferralQuery):
    store = storage.load_store()
    return {
        "domain": guess_domain(query.company, query.company_domain),
        "links": build_links(query.company, query.title, store["referral"].get("college", "")),
        "groups": {key: group["label"] for key, group in PEOPLE_GROUPS.items()},
        "apollo_key_set": bool(store["referral"].get("apollo_api_key")),
    }


@app.post("/api/referrals/apollo")
def referral_apollo(query: ApolloQuery):
    store = storage.load_store()
    domain = query.domain.strip().lower().replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
    try:
        return apollo_people(store["referral"].get("apollo_api_key"), domain, query.group, query.company)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/resume")
async def upload_resume(file: UploadFile = File(...)):
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "Resume is too large (max 10 MB).")
    try:
        profile = build_profile(file.filename, content)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(400, "Could not read this file. Try saving your resume as PDF or DOCX again.")
    store = storage.load_store()
    store["profile"] = profile
    storage.save_store(store)
    return public_profile(profile)


@app.put("/api/profile")
def update_profile(update: ProfileUpdate):
    store = storage.load_store()
    if not store["profile"]:
        raise HTTPException(400, "Upload your resume first.")
    store["profile"]["skills"] = [s.strip() for s in update.skills if s.strip()]
    store["profile"]["keywords"] = [k.strip() for k in update.keywords if k.strip()]
    store["profile"]["experience_years"] = max(0, update.experience_years)
    if update.contact:
        store["profile"]["contact"] = update.contact.model_dump()
    storage.save_store(store)
    return public_profile(store["profile"])


@app.put("/api/settings")
def update_settings(settings: Settings):
    store = storage.load_store()
    data = settings.model_dump()
    data["days"] = max(1, min(30, data["days"]))
    data["max_pages"] = max(1, min(5, data["max_pages"]))
    data["min_score"] = max(0, min(100, data["min_score"]))
    data["locations"] = [l.strip() for l in data["locations"] if l.strip()]
    data["exclude_words"] = [w.strip() for w in data["exclude_words"] if w.strip()]
    store["settings"] = data
    storage.save_store(store)
    return data


@app.post("/api/sources")
def add_source(new: NewSource):
    url = new.url.strip()
    if not re.match(r"^https?://", url):
        url = "https://" + url
    if not re.match(r"^https?://[^/\s]+\.[^/\s]+", url):
        raise HTTPException(400, "That does not look like a website link.")
    store = storage.load_store()
    if any(s["url"].rstrip("/") == url.rstrip("/") for s in store["sources"]):
        raise HTTPException(400, "This link is already in your list.")
    source_type = detect_type(url)
    host = re.sub(r"^www\.", "", url.split("/")[2])
    first_path = url.split("/")[3] if len(url.split("/")) > 3 else ""
    if source_type == "custom" and first_path:
        host = f"{host}/{first_path}"
    source = {
        "id": uuid.uuid4().hex[:8],
        "name": (new.name or "").strip() or host,
        "type": source_type,
        "url": url,
        "enabled": True,
        "custom": True,
    }
    store["sources"].append(source)
    storage.save_store(store)
    return store["sources"]


@app.put("/api/sources/{source_id}")
def toggle_source(source_id: str, toggle: SourceToggle):
    store = storage.load_store()
    for source in store["sources"]:
        if source["id"] == source_id:
            source["enabled"] = toggle.enabled
    storage.save_store(store)
    return store["sources"]


@app.delete("/api/sources/{source_id}")
def delete_source(source_id: str):
    store = storage.load_store()
    store["sources"] = [s for s in store["sources"] if s["id"] != source_id]
    storage.save_store(store)
    return store["sources"]


@app.post("/api/search")
def search():
    store = storage.load_store()
    if not store["profile"]:
        raise HTTPException(400, "Upload your resume first.")
    if not any(s.get("enabled") for s in store["sources"]):
        raise HTTPException(400, "Turn on at least one job portal.")
    results = run_search(store)
    storage.save_results(results)
    return visible_results(storage.load_store())


def remember(bucket, job):
    store = storage.load_store()
    store[bucket][job.key] = {**job.model_dump(), "at": storage.now_iso()}
    storage.save_store(store)
    return list(store[bucket].values())


@app.post("/api/blacklist/jobs")
def hide_job(job: HideJob):
    return remember("blacklist_jobs", job)


@app.delete("/api/blacklist/jobs/{key}")
def unhide_job(key: str):
    store = storage.load_store()
    store["blacklist_jobs"].pop(key, None)
    storage.save_store(store)
    return list(store["blacklist_jobs"].values())


@app.post("/api/applied")
def mark_applied(job: HideJob):
    return remember("applied", job)


@app.delete("/api/applied/{key}")
def unmark_applied(key: str):
    store = storage.load_store()
    store["applied"].pop(key, None)
    storage.save_store(store)
    return list(store["applied"].values())


@app.post("/api/blacklist/companies")
def hide_company(company: Company):
    store = storage.load_store()
    name = company.name.strip()
    if name and name.lower() not in [c.lower() for c in store["blacklist_companies"]]:
        store["blacklist_companies"].append(name)
    storage.save_store(store)
    return store["blacklist_companies"]


@app.delete("/api/blacklist/companies/{name}")
def unhide_company(name: str):
    store = storage.load_store()
    store["blacklist_companies"] = [c for c in store["blacklist_companies"] if c.lower() != name.lower()]
    storage.save_store(store)
    return store["blacklist_companies"]


FRONTEND_DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist")

if os.path.isdir(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{path:path}")
    def frontend(path: str):
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
