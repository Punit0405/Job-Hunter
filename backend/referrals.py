import re
from urllib.parse import quote, quote_plus

import requests

APOLLO_SEARCH = "https://api.apollo.io/api/v1/mixed_people/api_search"

COMPANY_SUFFIXES = r"\b(inc|incorporated|ltd|limited|llc|llp|pvt|private|corp|corporation|co|company|plc|technologies|technology|solutions|services|software|labs|india|global)\b"

PEOPLE_GROUPS = {
    "engineers": {
        "label": "Engineers in your role",
        "titles": ["software engineer", "senior software engineer", "developer", "tech lead", "engineering manager"],
    },
    "recruiters": {
        "label": "Recruiters / HR",
        "titles": ["recruiter", "talent acquisition", "technical recruiter", "hr manager", "hiring"],
    },
    "managers": {
        "label": "Hiring managers",
        "titles": ["engineering manager", "head of engineering", "director of engineering", "cto", "vp engineering"],
    },
}


GENERIC_DOMAINS = {"gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com", "rediffmail.com", "live.com", "icloud.com"}


def guess_domain(company, known_domain=None):
    if known_domain and known_domain.lower() not in GENERIC_DOMAINS:
        return known_domain.lower().replace("www.", "").strip("/")
    name = re.sub(COMPANY_SUFFIXES, " ", (company or "").lower())
    name = re.sub(r"[^a-z0-9]", "", name)
    return f"{name}.com" if name else ""


def clean_company(company):
    name = re.sub(r"\b(pvt|private|ltd|limited|inc|llc|llp|corp|corporation|plc)\b\.?", " ", company or "", flags=re.I)
    return re.sub(r"\s+", " ", name).strip(" ,.-") or company


def short_role(title):
    title = re.sub(r"\(.*?\)|\[.*?\]", " ", title or "")
    title = re.split(r"\s[-|–,/]\s|\s@\s", title)[0]
    title = re.sub(r"\b(senior|sr\.?|junior|jr\.?|lead|staff|principal|ii|iii|iv|i)\b", " ", title, flags=re.I)
    return re.sub(r"\s+", " ", title).strip() or "software engineer"


def linkedin_people(keywords):
    return f"https://www.linkedin.com/search/results/people/?keywords={quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"


def build_links(company, title, college=""):
    company = clean_company(company)
    role = short_role(title)
    links = [
        {"label": f"People at {company} working as {role}", "url": linkedin_people(f"{company} {role}"),
         "hint": "Best for referrals: same team or similar role"},
        {"label": f"Recruiters at {company}", "url": linkedin_people(f"{company} recruiter talent acquisition"),
         "hint": "Recruiters can push your profile directly"},
        {"label": f"Engineering managers at {company}", "url": linkedin_people(f"{company} engineering manager"),
         "hint": "Possible hiring manager"},
        {"label": f"Hiring posts about {role} at {company}",
         "url": f"https://www.linkedin.com/search/results/content/?keywords={quote(f'{company} hiring {role}')}&sortBy=%22date_posted%22",
         "hint": "People who posted about this opening"},
        {"label": "Google search for LinkedIn profiles",
         "url": "https://www.google.com/search?q=" + quote_plus(f'site:linkedin.com/in "{company}" "{role}"'),
         "hint": "Finds profiles LinkedIn search misses"},
        {"label": f"Search {company} on Apollo (needs Apollo login)",
         "url": f"https://app.apollo.io/#/people?page=1&qKeywords={quote(company)}",
         "hint": "Opens Apollo in your browser"},
    ]
    if college:
        links.insert(1, {"label": f"{college} alumni at {company}", "url": linkedin_people(f"{company} {college}"),
                         "hint": "Alumni reply more often"})
    return links


def apollo_people(api_key, domain, group, company=""):
    if not api_key:
        raise ValueError("Add your Apollo API key first (in the Referral settings).")
    if not domain:
        raise ValueError("Enter the company website domain, e.g. acme.com")
    titles = PEOPLE_GROUPS.get(group, PEOPLE_GROUPS["engineers"])["titles"]
    params = [("q_organization_domains_list[]", domain), ("per_page", "25"), ("page", "1")]
    params += [("person_titles[]", t) for t in titles]
    headers = {"x-api-key": api_key, "Content-Type": "application/json", "Cache-Control": "no-cache"}
    try:
        response = requests.post(APOLLO_SEARCH, params=params, headers=headers, timeout=25)
    except requests.RequestException:
        raise ValueError("Could not reach Apollo. Check your internet connection.")
    if response.status_code == 401:
        raise ValueError("Apollo says the API key is not valid.")
    if response.status_code == 403:
        raise ValueError("Your Apollo key can't use People Search. Create a key with 'mixed_people/api_search' "
                         "access (or a master key) in Apollo > Settings > Integrations > API.")
    if response.status_code == 429:
        raise ValueError("Apollo rate limit reached. Try again later.")
    if response.status_code != 200:
        raise ValueError(f"Apollo returned an error (HTTP {response.status_code}).")
    try:
        data = response.json()
    except ValueError:
        raise ValueError("Apollo sent an unexpected response.")

    people = []
    for person in data.get("people") or []:
        first = person.get("first_name") or ""
        last = person.get("last_name_obfuscated") or person.get("last_name") or ""
        org = (person.get("organization") or {}).get("name") or company
        person_title = person.get("title") or ""
        people.append({
            "first_name": first,
            "name": f"{first} {last}".strip(),
            "title": person_title,
            "company": org,
            "has_email": bool(person.get("has_email")),
            "linkedin_search": linkedin_people(f"{first} {person_title} {org}".strip()),
        })
    return {"total": data.get("total_entries", len(people)), "people": people}
