"""University PhD program details: intake terms, deadlines, tests, documents.

Everything is read from the university's own public pages found through the search key.
It is best effort: wording on admissions pages varies, so every fact comes with its source link.
Nothing is guessed. If a fact is not on the pages checked it is left empty.
"""
import html
import re
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus, urlparse

import requests

import finder_core as core

_MONTHS = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_DATE = re.compile(rf"\b({_MONTHS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!\s*(?:am|pm|:))", re.I)
_TERM = re.compile(r"\b(fall|autumn|spring|summer)\b", re.I)
_TERM_CTX = re.compile(r"admission|admit|apply|application|deadline|start|enter|matriculat|intake|entry|semester|term", re.I)
_NUMWORD = {"one": 1, "two": 2, "three": 3, "four": 4, "1": 1, "2": 2, "3": 3, "4": 4}


LEVELS = {"phd": ("PhD", "PhD"), "master": ("Master's", "master's degree"), "bachelor": ("Bachelor's", "bachelor's undergraduate"),
          "diploma": ("Diploma or certificate", "diploma certificate")}


def level_words(level):
    """(label to show, words to search for) for a course level."""
    return LEVELS.get(level or "phd", LEVELS["phd"])


def program_links(university, field_name, domain="", level="phd"):
    """Search links the student can always open, even without a search key."""
    def g(q):
        return "https://www.google.com/search?q=" + quote_plus(q)
    base = f"{university} {level_words(level)[1]} {field_name}".replace("  ", " ")
    site = f" site:{domain}" if domain else ""
    return [
        {"label": "Admissions and requirements", "url": g(f"{base} admissions requirements{site}")},
        {"label": "Deadlines", "url": g(f"{base} application deadline{site}")},
        {"label": "Funding and fees", "url": g(f"{base} funding stipend application fee{site}")},
    ]


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if 12 < len(s.strip()) < 420]


def _first(sents, pattern, prefer=r"ph\.?d|doctoral"):
    hits = [s for s in sents if re.search(pattern, s, re.I)]
    for s in hits:
        if re.search(prefer, s, re.I):
            return s
    return hits[0] if hits else ""


def gre_status(sent):
    low = sent.lower()
    if re.search(r"not (?:be )?(?:required|needed|necessary|mandatory)|no longer (?:require|need)|waive|do(?:es)? not require", low):
        return "Not required"
    if re.search(r"not (?:accept|consider|review)|will not be (?:accepted|considered|reviewed)|no longer (?:accept|consider)", low):
        return "Not accepted"
    if "optional" in low or "recommended but" in low or "not mandatory" in low:
        return "Optional"
    if re.search(r"\b(?:required|must submit|must provide|mandatory|need to submit)\b", low):
        return "Required"
    return "Mentioned"


AREA_WORDS = {
    "Machine learning": r"machine learning", "Artificial intelligence": r"artificial intelligence|(?-i:\bAI\b)",
    "Natural language processing": r"natural language|(?-i:\bNLP\b)", "Computer vision": r"computer vision",
    "Robotics": r"robotics", "Theory": r"\btheory\b|algorithms", "Systems": r"\bsystems\b|operating systems",
    "Security and privacy": r"security|cryptograph|privacy", "Databases and data science": r"databases?|data science|data mining",
    "Human-computer interaction": r"human[- ]computer interaction|(?-i:\bHCI\b)", "Graphics": r"graphics|visualization",
    "Networks": r"networking|networks\b", "Software engineering": r"software engineering|programming languages",
    "Bioinformatics": r"bioinformatics|computational biology", "Quantum": r"quantum",
}


_MASTER_REQ = re.compile(
    r"master'?s?(?: degree)?\s*(?:is|are)?\s*(?:required|necessary|mandatory|a prerequisite)|"
    r"(?:must|should|need to|required to)\s+(?:hold|have|possess|complete[d]?|earn(?:ed)?)[^.]{0,40}master|"
    r"requires?\s+(?:a|an|the)?\s*master|(?:holding|completion of|completed)\s+(?:a|an|the)?\s*master'?s[^.]{0,20}(?:required|necessary|prerequisite)|"
    r"only\s+(?:applicants|candidates|students)\s+with\s+(?:a|an)\s+master", re.I)
_BACH_OK = re.compile(
    r"(?:bachelor|undergraduate|baccalaureate|B\.?S\.?c?\b|B\.?A\.?\b|B\.?Tech|B\.?E\.\b)[^.]{0,80}"
    r"(?:accepted|sufficient|eligible|may apply|can apply|are welcome|is welcome|required|or (?:its |an )?equivalent|"
    r"or master|and master)|"
    r"(?:hold|holds|holding|have|earned|completed|possess)[^.]{0,40}(?:bachelor|baccalaureate|undergraduate degree)|"
    r"(?:bachelor'?s|undergraduate)\s+degree\s+(?:from|in|with)|direct(?:ly)? (?:from|after) (?:a )?bachelor", re.I)
_MASTER_PREF = re.compile(r"master'?s?[^.]{0,40}(?:preferred|strongly encouraged|advantage|typical|most (?:admitted|students))|"
                          r"most (?:admitted|successful) (?:applicants|students)[^.]{0,60}master", re.I)


def entry_level(sents, sent_src):
    """What the pages say about the degree you need before the PhD: bachelor's accepted, master's required or preferred."""
    out = {}
    for s in sents:
        if not re.search(r"admission|admit|apply|applicant|eligib|requirement|prerequisite|candidate|enrol|degree", s, re.I):
            continue
        if "master" not in out and _MASTER_REQ.search(s) and not re.search(r"bachelor.{0,40}(?:or|and)\s+master|master.{0,10}or\s+bachelor", s, re.I):
            out["master"] = ("required", s[:200], sent_src.get(s, ""))
        if "master" not in out and _MASTER_PREF.search(s):
            out["master"] = ("preferred", s[:200], sent_src.get(s, ""))
        if "bachelor" not in out and _BACH_OK.search(s) and not _MASTER_REQ.search(s):
            out["bachelor"] = ("accepted", s[:200], sent_src.get(s, ""))
    return {k: {"status": v[0], "note": v[1], "url": v[2]} for k, v in out.items()}


def entry_for(info, qual):
    """(text, url, note) for the person's qualification. qual is 'bachelor', 'master' or ''. Never guesses."""
    ent = (info or {}).get("entry") or {}
    if not qual:
        return "", "", ""
    m, b = ent.get("master"), ent.get("bachelor")
    if qual == "bachelor":
        if m and m["status"] == "required":
            return "Master's degree required (not open from a bachelor's)", m["url"], m["note"]
        if b:
            extra = " (master's is preferred)" if m and m["status"] == "preferred" else ""
            return "Bachelor's degree accepted" + extra, b["url"], b["note"]
        if m:
            return "Master's preferred; check the page for bachelor's applicants", m["url"], m["note"]
        return "", "", ""
    # master's holder
    if m or b:
        x = m or b
        return "Master's accepted", x["url"], x["note"]
    return "", "", ""


def extract_program(pages):
    """pages = [(url, html)]. Returns a dict of facts and the sentence each came from."""
    sents, sent_src = [], {}
    for url, raw in pages:
        for s in _sentences(core.page_text(raw)):
            sents.append(s)
            sent_src.setdefault(s, url)
    text = " ".join(sents)
    out = {"terms": [], "fall_only": False, "deadlines": [], "gre": "", "gre_note": "", "toefl": "", "ielts": "",
           "gpa": "", "fee": "", "documents": [], "style": [], "sources": {}, "entry": {}}

    # intake terms
    terms = set()
    for s in sents:
        if _TERM.search(s) and _TERM_CTX.search(s) and re.search(r"ph\.?d|doctoral|graduate|program", s, re.I):
            for m in _TERM.finditer(s):
                terms.add("Fall" if m.group(1).lower() in ("fall", "autumn") else m.group(1).capitalize())
            if re.search(r"\bonly\b", s, re.I) and re.search(r"fall|autumn", s, re.I) and len(terms) == 1:
                out["fall_only"] = True
    out["terms"] = [t for t in ("Fall", "Spring", "Summer") if t in terms]
    if len(out["terms"]) > 1:
        out["fall_only"] = False

    # deadlines
    seen = set()
    for s in sents:
        if re.search(r"deadline|\bdue\b|apply by|must be (?:received|submitted)", s, re.I):
            for m in _DATE.finditer(s):
                d = f"{m.group(1)[:3].title()} {int(m.group(2))}"
                if d in seen:
                    continue
                seen.add(d)
                out["deadlines"].append({"date": f"{m.group(1).title()} {int(m.group(2))}", "context": s[:170],
                                         "url": sent_src.get(s, "")})
            if len(out["deadlines"]) >= 4:
                break

    out["entry"] = entry_level(sents, sent_src)

    gre = _first(sents, r"\bGRE\b")
    if gre:
        out["gre"], out["gre_note"], out["sources"]["gre"] = gre_status(gre), gre[:200], sent_src.get(gre, "")

    toefl = _first(sents, r"TOEFL")
    if toefl:
        nums = [int(n) for n in re.findall(r"\b(\d{2,3})\b", toefl) if 60 <= int(n) <= 120]
        if nums:
            out["toefl"] = f"TOEFL iBT {min(nums)}+"
            out["sources"]["toefl"] = sent_src.get(toefl, "")
    ielts = _first(sents, r"IELTS")
    if ielts:
        nums = [float(n) for n in re.findall(r"\b(\d(?:\.\d)?)\b", ielts) if 5.5 <= float(n) <= 9]
        if nums:
            out["ielts"] = f"IELTS {min(nums)}+"
            out["sources"]["ielts"] = sent_src.get(ielts, "")

    gpa = _first(sents, r"\bGPA\b|grade point")
    if gpa:
        nums = [n for n in re.findall(r"\b([2-4]\.\d{1,2})\b", gpa) if 2.5 <= float(n) <= 4.0]
        if nums:
            out["gpa"] = f"{nums[0]} (on a 4.0 scale; as stated on the page)"
            out["sources"]["gpa"] = sent_src.get(gpa, "")

    fee = _first(sents, r"application fee|\bfee\b")
    if fee:
        m = re.search(r"\$\s?(\d{2,3})\b", fee)
        if m:
            out["fee"] = f"${m.group(1)}"
            out["sources"]["fee"] = sent_src.get(fee, "")

    low = text.lower()
    docs = []
    if re.search(r"statement of purpose|personal statement|research statement|statement of intent|purpose statement", low):
        docs.append("Statement of purpose")
    m = re.search(r"\b(one|two|three|four|[1-4])\s+(?:\(\d\)\s+)?(?:academic\s+|professional\s+)?(?:letters?|recommendations?)\b", low)
    if m:
        docs.append(f"{_NUMWORD[m.group(1)]} recommendation letters")
    elif re.search(r"letters? of recommendation|recommendation letters?|recommenders?", low):
        docs.append("Recommendation letters")
    if re.search(r"curriculum vitae|\bcv\b|résumé|resume", low):
        docs.append("CV / resume")
    if "transcript" in low:
        docs.append("Transcripts")
    if re.search(r"writing sample|sample of (?:your )?writing", low):
        docs.append("Writing sample")
    out["documents"] = docs

    style = []
    if re.search(r"\brotations?\b", low):
        style.append("Lab rotations: you are admitted to the program first and pick an advisor later")
    if re.search(r"need not (?:contact|identify)|not (?:necessary|required|needed) to (?:contact|identify)|"
                 r"do not need to (?:contact|identify|find)", low):
        style.append("You do not have to contact faculty before applying")
    if re.search(r"(?:must|should|need to|encouraged to|required to) (?:identify|list|name|indicate|select)[^.]{0,80}(?:faculty|advisor|professor)", low) \
            or re.search(r"(?:faculty|professor)s? (?:of interest|you (?:would|wish|want) to work)", low):
        style.append("Name the faculty you want to work with in your application")
    if re.search(r"(?:faculty (?:member|advisor)|advisor) (?:must|has to) (?:agree|accept|sponsor)|must have (?:a )?(?:faculty )?(?:advisor|sponsor)|"
                 r"(?:find|secure) (?:a )?(?:faculty )?(?:advisor|sponsor)", low):
        style.append("A faculty member must agree to advise you (professor-based admission)")
    out["style"] = style
    out["areas"] = [k for k, pat in AREA_WORDS.items() if re.search(pat, text, re.I)]
    out["found_any"] = bool(out["terms"] or out["deadlines"] or out["gre"] or out["toefl"] or out["ielts"]
                            or out["gpa"] or out["fee"] or out["documents"] or out["style"])
    return out


def program_info(university, domain, field_name, brave_key, start_term="", level="phd"):
    """Look up the program pages (PhD, master's, bachelor's or diploma) of one university. Always returns a dict with a `status`."""
    info = {"status": "no_key", "pages": [], "title": "", "url": ""}
    if not brave_key:
        return info
    query = (f"{university} {level_words(level)[1]} {field_name} admissions requirements deadline".replace("  ", " ")
             + (f" site:{domain}" if domain else ""))
    try:
        core._brave_throttle()
        r = requests.get("https://api.search.brave.com/res/v1/web/search", params={"q": query, "count": 8},
                         headers={"Accept": "application/json", "X-Subscription-Token": brave_key}, timeout=20)
        if r.status_code != 200:
            return {**info, "status": "search_error", "detail": f"search service returned {r.status_code}"}
        urls = [x["url"] for x in (r.json().get("web") or {}).get("results", []) if x.get("url")]
    except requests.RequestException as e:
        return {**info, "status": "search_error", "detail": str(e)}

    pages, lm = [], ""
    for url in urls:
        if len(pages) >= 4:
            break
        host = urlparse(url).hostname or ""
        if domain and core.base_domain(host) != domain:
            continue
        try:
            p = requests.get(url, headers={"User-Agent": core.UA}, timeout=15)
        except requests.RequestException:
            continue
        ctype = (getattr(p, "headers", None) or {}).get("content-type", "")
        if p.status_code != 200 or "pdf" in ctype.lower() or "pdf" in url.lower().split("?")[0][-4:]:
            continue
        pages.append((url, p.text[:600000]))
        if len(pages) == 1:
            lm = (getattr(p, "headers", None) or {}).get("last-modified", "")
    if not pages:
        return {**info, "status": "not_found"}
    out = extract_program(pages)
    title = re.search(r"<title[^>]*>(.*?)</title>", pages[0][1][:100000], re.I | re.S)
    out.update(checked=time.strftime("%d %b %Y, %H:%M"), modified=lm[:25],
               status="found" if out["found_any"] else "not_found", pages=[u for u, _ in pages],
               url=pages[0][0], title=html.unescape(re.sub(r"\s+", " ", title.group(1))).strip()[:120] if title else "")
    return out


def term_check(info, start_term):
    """(icon, sentence) saying whether the chosen start season appears among the intake terms found."""
    season = (start_term or "").split(" ")[0]
    terms = info.get("terms") or []
    if not season:
        return "", ""
    if not terms:
        return "➖", f"Intake term not found on the pages checked. You planned {start_term}."
    if season in terms:
        return "✅", f"Lists a {season} intake (found: {', '.join(terms)})"
    return "⚠️", f"No {season} intake found. Terms found: {', '.join(terms)}" + (" (Fall only)" if info.get("fall_only") else "")


def enrich_programs(unis, field_name, brave_key, start_term="", on_progress=None, level="phd"):
    """unis = [{"university", "domain"}]. Returns {university: info}."""
    out, done = {}, 0

    def one(u):
        return u["university"], program_info(u["university"], u.get("domain", ""), field_name, brave_key, start_term, level)

    with ThreadPoolExecutor(max_workers=4) as ex:
        for name, info in ex.map(one, unis):
            out[name] = info
            done += 1
            if on_progress:
                on_progress(done, len(unis))
    return out
