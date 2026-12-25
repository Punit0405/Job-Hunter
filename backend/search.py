import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import matcher
from sources import LINK_ONLY, SCRAPERS, quick_links
from storage import now_iso

MAX_KEYWORDS = 5


def run_source(source, query):
    started = time.time()
    try:
        jobs = SCRAPERS[source["type"]](source, query)
        return jobs, {"source": source["name"], "ok": True, "found": len(jobs), "message": "",
                      "seconds": round(time.time() - started, 1)}
    except Exception as e:
        message = str(e) or e.__class__.__name__
        return [], {"source": source["name"], "ok": False, "found": 0, "message": message,
                    "seconds": round(time.time() - started, 1)}


def is_hidden(job, store):
    if job["key"] in store["blacklist_jobs"] or job["key"] in store["applied"]:
        return True
    if job.get("url") and any(b.get("url") == job["url"] for b in store["blacklist_jobs"].values()):
        return True
    blocked = {c.strip().lower() for c in store["blacklist_companies"]}
    return job["company"].strip().lower() in blocked


def run_search(store):
    settings = store["settings"]
    profile = store["profile"]
    keywords = [k.strip() for k in profile.get("keywords") or [] if k.strip()][:MAX_KEYWORDS]
    query = {
        "keywords": keywords or ["Software Engineer"],
        "locations": [l.strip() for l in settings.get("locations") or [] if l.strip()],
        "days": max(1, int(settings.get("days") or 3)),
        "max_pages": max(1, min(5, int(settings.get("max_pages") or 3))),
        "include_remote": bool(settings.get("include_remote")),
    }

    enabled = [s for s in store["sources"] if s.get("enabled")]
    scrape_sources = [s for s in enabled if s["type"] in SCRAPERS]
    link_sources = [s for s in enabled if s["type"] in LINK_ONLY]

    raw_jobs, statuses = [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(run_source, s, query) for s in scrape_sources]
        for future in as_completed(futures):
            jobs, status = future.result()
            raw_jobs.extend(jobs)
            statuses.append(status)

    quick = []
    for source in link_sources:
        quick.extend(quick_links.build(source, query))

    matched = []
    for job in raw_jobs:
        if not job.get("title") or not job.get("url"):
            continue
        if not matcher.is_recent(job, query["days"]):
            continue
        if not matcher.location_ok(job, query["locations"], query["include_remote"]):
            continue
        scored = matcher.score_job(job, profile, settings)
        if scored and scored["score"] >= int(settings.get("min_score") or 0):
            matched.append(scored)

    matched = matcher.dedupe(matched)
    matched.sort(key=lambda j: (j["score"], j.get("posted_at") or ""), reverse=True)

    return {
        "jobs": matched,
        "statuses": sorted(statuses, key=lambda s: s["source"]),
        "quick_links": quick,
        "searched_at": now_iso(),
        "total_scanned": len(raw_jobs),
        "query": query,
    }
