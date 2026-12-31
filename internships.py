"""Summer research internship programs: application window, eligibility, period, stipend.

Each program's official page is found with the search key and read live. Nothing is stored and nothing is guessed:
a fact that is not on the page is left empty, and every card links to the page and says when it was read.
"""
import re
import time
from datetime import date
from urllib.parse import quote_plus, urlparse

import requests

import finder_core as core
import programs

# (name, ISO country, words that must appear in the page address or title, extra search words)
SEEDS = [
    ("IAS Summer Research Fellowship", "IN", ["ias", "academy"], "Indian Academy of Sciences"),
    ("INSA Summer Research Fellowship", "IN", ["insa"], "Indian National Science Academy"),
    ("NASI Summer Research Fellowship", "IN", ["nasi"], "National Academy of Sciences India"),
    ("IISc Summer Research Fellowship", "IN", ["iisc"], "Indian Institute of Science"),
    ("TIFR Visiting Students Research Programme", "IN", ["tifr"], "VSRP"),
    ("IIT Kanpur SURGE", "IN", ["iitk", "kanpur", "surge"], "Summer Undergraduate Research Graduate Excellence"),
    ("IIT Madras Summer Fellowship", "IN", ["iitm", "madras"], "summer research"),
    ("IIT Gandhinagar Summer Research Internship", "IN", ["iitgn", "gandhinagar"], "summer research"),
    ("IIT Delhi Summer Internship", "IN", ["iitd", "delhi"], "summer research"),
    ("IIT Bombay Summer Research Internship", "IN", ["iitb", "bombay"], "summer research"),
    ("IISER Summer Research Programme", "IN", ["iiser"], "summer"),
    ("Caltech SURF", "US", ["caltech"], "Summer Undergraduate Research Fellowships"),
    ("MIT Summer Research Program MSRP", "US", ["mit.edu"], "MIT Summer Research Program"),
    ("NSF REU computer science", "US", ["reu", "nsf"], "Research Experiences for Undergraduates"),
    ("CMU Robotics Institute Summer Scholars RISS", "US", ["cmu", "ri.cmu"], "RISS"),
    ("DAAD WISE", "DE", ["daad"], "Working Internships in Science and Engineering"),
    ("DAAD RISE Germany", "DE", ["daad"], "Research Internships in Science and Engineering"),
    ("Max Planck summer internship", "DE", ["mpg", "mpi", "max-planck", "maxplanck"], "research"),
    ("Mitacs Globalink Research Internship", "CA", ["mitacs"], "Globalink"),
    ("Mila research internship", "CA", ["mila"], "Montreal"),
    ("EPFL Summer in the Lab", "CH", ["epfl"], "summer"),
    ("ETH Zurich Student Summer Research Fellowship", "CH", ["ethz", "eth"], "SSRF"),
    ("Imperial College UROP", "GB", ["imperial"], "Undergraduate Research Opportunities Programme"),
    ("NUS Undergraduate Research Opportunities", "SG", ["nus"], "summer"),
    ("NTU URECA", "SG", ["ntu"], "Undergraduate Research Experience on Campus"),
    ("JSPS Summer Program", "JP", ["jsps"], "Japan"),
    ("RIKEN summer internship", "JP", ["riken"], "international program associate"),
]

_SKIP_HOSTS = ("youtube.", "facebook.", "linkedin.", "quora.", "reddit.", "glassdoor.", "indeed.", "wikipedia.",
               "instagram.", "twitter.", "x.com", "naukri.", "internshala.", "shiksha.", "collegedunia.")

_MONTHS = programs._MONTHS
_DATE_A = re.compile(rf"\b({_MONTHS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!\s*(?:am|pm|:))", re.I)
_DATE_B = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTHS})\b", re.I)
_APPLY = re.compile(r"deadline|last date|closes?|closing|apply by|applications?\b.{0,40}\b(?:open|invited|received|due|begin)|"
                    r"(?:open|opens|begins?)\b.{0,30}\bapplications?|registration|submit.{0,30}by", re.I)
_ELIG = re.compile(r"eligib|must be|should be|open to|are eligible|students? (?:who are )?(?:pursuing|enrolled|currently|studying|in their)|"
                   r"\bCGPA\b|\bCPI\b|\bGPA\b|(?:second|third|final|pre-final|penultimate)[- ]year|undergraduate|"
                   r"B\.?\s?Tech|B\.?\s?E\.|B\.?\s?Sc|M\.?\s?Sc|M\.?\s?Tech|bachelor|master", re.I)
_PERIOD = re.compile(r"duration|\bweeks?\b|\bmonths?\b|period|(?:May|June|July|August)\b.{0,40}(?:May|June|July|August)|"
                     r"from (?:May|June|July)", re.I)
_STIPEND = re.compile(r"stipend|honorari|fellowship amount|financial support|per month|monthly|₹|\bRs\.?\s?\d|INR|\$\s?\d|€\s?\d|£\s?\d|EUR\s?\d", re.I)
_HOW = re.compile(r"apply (?:online|through|via|using|at)|online (?:portal|application|form)|application (?:portal|form)|"
                  r"send (?:your|an) (?:application|email|cv)|submit.{0,40}(?:portal|online|form|email)", re.I)


def target_year(today=None):
    """The summer being planned: next year after September, this year before."""
    t = today or date.today()
    return t.year + 1 if t.month >= 9 else t.year


def google_link(q):
    return "https://www.google.com/search?q=" + quote_plus(q)


def extract_internship(page_html, url=""):
    """Facts from one program page. Every list item keeps the sentence it came from."""
    text = core.page_text(page_html)
    sents = programs._sentences(text)
    out = {"window": [], "eligibility": [], "period": "", "stipend": "", "how": "", "year_note": ""}

    seen = set()
    for s in sents:
        if not _APPLY.search(s):
            continue
        found = [f"{m.group(1).title()[:3]} {int(m.group(2))}" for m in _DATE_A.finditer(s)] + \
                [f"{int(m.group(1))} {m.group(2).title()[:3]}" for m in _DATE_B.finditer(s)]
        for d in found:
            if d not in seen:
                seen.add(d)
                out["window"].append({"date": d, "context": s[:200]})
        if len(out["window"]) >= 4:
            break

    for s in sents:
        if _ELIG.search(s) and re.search(r"eligib|must|should|open to|require|CGPA|CPI|GPA|pursuing|enrolled|year", s, re.I) \
                and len(s) < 300 and s not in out["eligibility"]:
            out["eligibility"].append(s)
            if len(out["eligibility"]) >= 3:
                break

    for key, pat in (("period", _PERIOD), ("stipend", _STIPEND), ("how", _HOW)):
        for s in sents:
            if pat.search(s) and len(s) < 300:
                if key == "period" and not re.search(r"internship|fellowship|programme|program|summer|research", s, re.I):
                    continue
                out[key] = s
                break

    years = {int(y) for y in re.findall(r"\b(20[2-4]\d)\b", text)}
    ty = target_year()
    if ty in years:
        out["year_note"] = f"✅ Page mentions {ty}"
    elif years and max(years) < ty:
        out["year_note"] = f"⚠️ Newest year on the page is {max(years)}: check that it is updated for {ty}"
    else:
        out["year_note"] = "Page shows no year: check it is the current cycle"
    out["found_any"] = bool(out["window"] or out["eligibility"] or out["period"] or out["stipend"] or out["how"])
    return out


def _search(query, brave_key, count=6):
    core._brave_throttle()
    r = requests.get("https://api.search.brave.com/res/v1/web/search", params={"q": query, "count": count},
                     headers={"Accept": "application/json", "X-Subscription-Token": brave_key}, timeout=20)
    if r.status_code != 200:
        raise requests.RequestException(f"search service returned {r.status_code}")
    return [(x.get("url", ""), x.get("title", "")) for x in (r.json().get("web") or {}).get("results", []) if x.get("url")]


def _fetch(url):
    try:
        p = requests.get(url, headers={"User-Agent": core.UA}, timeout=15)
    except requests.RequestException:
        return None
    ctype = (getattr(p, "headers", None) or {}).get("content-type", "")
    if p.status_code != 200 or "pdf" in ctype.lower() or url.lower().split("?")[0].endswith(".pdf"):
        return None
    return p


def read_program(name, code, must, extra, field_name, brave_key):
    """One program: find its official page, read it. Always returns a dict."""
    base = {"name": name, "country": code, "url": "", "title": "", "status": "no_key",
            "links": [{"label": "Search for this program", "url": google_link(f"{name} {target_year()} apply eligibility deadline")}]}
    if not brave_key:
        return base
    q = f"{name} {extra} {target_year()} apply eligibility deadline".replace("  ", " ")
    try:
        results = _search(q, brave_key)
    except requests.RequestException as e:
        return {**base, "status": "search_error", "detail": str(e)}
    for url, title in results:
        host = (urlparse(url).hostname or "").lower()
        if any(b in host for b in _SKIP_HOSTS):
            continue
        hay = (url + " " + title).lower()
        if must and not any(m in hay for m in must):
            continue
        p = _fetch(url)
        if p is None:
            continue
        facts = extract_internship(p.text[:600000], url)
        if not facts["found_any"]:
            continue
        mod = (getattr(p, "headers", None) or {}).get("Last-Modified", "")
        return {**base, **facts, "url": url, "title": title or name, "status": "found",
                "checked": time.strftime("%d %b %Y, %H:%M"), "modified": mod[:16] if mod else ""}
    return {**base, "status": "not_found"}


def pick_seeds(code, limit=12):
    """Programs for a country, or a spread across countries for 'anywhere'."""
    if code:
        return [s for s in SEEDS if s[1] == code][:limit]
    by = {}
    for s in SEEDS:
        by.setdefault(s[1], []).append(s)
    out, i = [], 0
    while len(out) < limit and any(i < len(v) for v in by.values()):
        for v in by.values():
            if i < len(v) and len(out) < limit:
                out.append(v[i])
        i += 1
    return out


def generic_queries(country_name, field_name):
    place = country_name or "worldwide"
    return [f"summer research internship {place} undergraduate {field_name} apply",
            f"research fellowship students {place} {field_name} summer application deadline"]


def find_programs(code, country_name, field_name, brave_key, on_progress=None):
    """Known programs for the place, plus pages found by a general search. Read live."""
    seeds = pick_seeds(code)
    rows = []
    total = len(seeds) + 2
    for i, (name, c, must, extra) in enumerate(seeds):
        rows.append(read_program(name, c, must, extra, field_name, brave_key))
        if on_progress:
            on_progress(i + 1, total)
    seen = {r["url"] for r in rows if r.get("url")}
    for j, q in enumerate(generic_queries(country_name, field_name)):
        if brave_key:
            try:
                for url, title in _search(q, brave_key, 8):
                    host = (urlparse(url).hostname or "").lower()
                    if url in seen or any(b in host for b in _SKIP_HOSTS):
                        continue
                    p = _fetch(url)
                    if p is None:
                        continue
                    facts = extract_internship(p.text[:600000], url)
                    if not facts["found_any"]:
                        continue
                    seen.add(url)
                    mod = (getattr(p, "headers", None) or {}).get("Last-Modified", "")
                    rows.append({"name": title or url, "country": code or "", "url": url, "title": title, "status": "found",
                                 "links": [], "checked": time.strftime("%d %b %Y, %H:%M"), "modified": mod[:16] if mod else "",
                                 "general": True, **facts})
                    if sum(1 for r in rows if r.get("general")) >= 6:
                        break
            except requests.RequestException:
                pass
        if on_progress:
            on_progress(len(seeds) + j + 1, total)
    return rows
