from urllib.parse import urlparse

from . import company_boards, hirist, linkedin, quick_links, remote_boards, wellfound

SCRAPERS = {
    "linkedin": linkedin.fetch,
    "hirist": hirist.fetch,
    "wellfound": wellfound.fetch,
    "remotive": remote_boards.fetch_remotive,
    "remoteok": remote_boards.fetch_remoteok,
    "himalayas": remote_boards.fetch_himalayas,
    "jobicy": remote_boards.fetch_jobicy,
    "weworkremotely": remote_boards.fetch_weworkremotely,
    "custom": company_boards.fetch,
}

LINK_ONLY = set(quick_links.BUILDERS)

HOST_TYPES = {
    "linkedin.com": "linkedin",
    "hirist.tech": "hirist",
    "hirist.com": "hirist",
    "wellfound.com": "wellfound",
    "angel.co": "wellfound",
    "remotive.com": "remotive",
    "remoteok.com": "remoteok",
    "himalayas.app": "himalayas",
    "jobicy.com": "jobicy",
    "weworkremotely.com": "weworkremotely",
    "naukri.com": "naukri",
    "indeed.com": "indeed",
    "foundit.in": "foundit",
    "instahyre.com": "instahyre",
    "cutshort.io": "cutshort",
}


def detect_type(url):
    host = urlparse(url).netloc.lower()
    for domain, source_type in HOST_TYPES.items():
        if host == domain or host.endswith("." + domain):
            return source_type
    return "custom"
