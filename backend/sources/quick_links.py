from urllib.parse import quote_plus

from .common import slug

NAUKRI_DAYS = [1, 3, 7, 15, 30]


def naukri(keyword, location, days):
    age = next((d for d in NAUKRI_DAYS if d >= days), 30)
    path = f"{slug(keyword)}-jobs"
    if location and location.lower() != "india":
        path += f"-in-{slug(location)}"
    return f"https://www.naukri.com/{path}?k={quote_plus(keyword)}&jobAge={age}"


def indeed(keyword, location, days):
    return f"https://in.indeed.com/jobs?q={quote_plus(keyword)}&l={quote_plus(location or '')}&fromage={min(days, 14)}&sort=date"


def foundit(keyword, location, days):
    return f"https://www.foundit.in/srp/results?query={quote_plus(keyword)}&locations={quote_plus(location or '')}&jobFreshness={days}&sort=1"


def instahyre(keyword, location, days):
    return f"https://www.instahyre.com/{slug(keyword)}-jobs/"


def cutshort(keyword, location, days):
    return f"https://cutshort.io/jobs/{slug(keyword)}-jobs"


BUILDERS = {
    "naukri": naukri,
    "indeed": indeed,
    "foundit": foundit,
    "instahyre": instahyre,
    "cutshort": cutshort,
}


def build(source, query):
    builder = BUILDERS[source["type"]]
    location = query["locations"][0] if query["locations"] else ""
    links = []
    for keyword in query["keywords"]:
        links.append({
            "source": source["name"],
            "keyword": keyword,
            "location": location,
            "url": builder(keyword, location, query["days"]),
        })
    return links
