"""
Search engine for the PhD / Internship Finder (working name).

Everything here talks to OpenAlex (free, no key). The Streamlit UI in app.py
only calls the functions below.

Pipeline:
  1. (optional) find universities in a country / state / city
  2. pull recent papers for the topic, limited to field, subfields and places
  3. rank likely professors (senior authors) by how close their recent papers
     are to the user's interest text
  4. drop likely students and people who have moved away
  5. group professors by university for the fit chart
"""
import html
import safety
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import quote_plus, urljoin, urlparse

import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

API = "https://api.openalex.org"

# OpenAlex "fields" (top level of its topic tree)
ALL_FIELDS = "All fields"
FIELDS = {
    ALL_FIELDS: None,
    "Computer Science": 17,
    "Engineering": 22,
    "Mathematics": 26,
    "Physics and Astronomy": 31,
    "Chemistry": 16,
    "Chemical Engineering": 15,
    "Materials Science": 25,
    "Biochemistry, Genetics and Molecular Biology": 13,
    "Agricultural and Biological Sciences": 11,
    "Immunology and Microbiology": 24,
    "Neuroscience": 28,
    "Medicine": 27,
    "Pharmacology, Toxicology and Pharmaceutics": 30,
    "Health Professions": 36,
    "Nursing": 29,
    "Dentistry": 35,
    "Veterinary": 34,
    "Environmental Science": 23,
    "Earth and Planetary Sciences": 19,
    "Energy": 21,
    "Economics, Econometrics and Finance": 20,
    "Business, Management and Accounting": 14,
    "Decision Sciences": 18,
    "Psychology": 32,
    "Social Sciences": 33,
    "Arts and Humanities": 12,
}

# Used only if the live subfield lookup fails (names and ids from OpenAlex's CS field)
STATIC_SUBFIELDS = {
    17: {
        "Artificial Intelligence": 1702,
        "Computer Vision and Pattern Recognition": 1707,
        "Human-Computer Interaction": 1709,
        "Information Systems": 1710,
        "Software": 1712,
        "Computer Networks and Communications": 1705,
        "Computer Graphics and Computer-Aided Design": 1704,
        "Computational Theory and Mathematics": 1703,
        "Hardware and Architecture": 1708,
        "Signal Processing": 1711,
        "Computer Science Applications": 1706,
    }
}

COUNTRIES = {
    "Anywhere in the world": None,
    "United States": "US", "United Kingdom": "GB", "Germany": "DE", "Canada": "CA",
    "India": "IN", "Australia": "AU", "France": "FR", "Netherlands": "NL",
    "Switzerland": "CH", "Sweden": "SE", "Denmark": "DK", "Finland": "FI",
    "Norway": "NO", "Austria": "AT", "Belgium": "BE", "Ireland": "IE",
    "Italy": "IT", "Spain": "ES", "Singapore": "SG", "Japan": "JP",
    "South Korea": "KR", "China": "CN", "Hong Kong": "HK", "Israel": "IL",
    "New Zealand": "NZ", "United Arab Emirates": "AE", "Saudi Arabia": "SA",
}

# Senior authors in many fields are last; first authors are usually students.
POSITION_WEIGHT = {"last": 1.0, "middle": 0.4, "first": 0.2}


def short_id(url):
    return url.rsplit("/", 1)[-1]


def api_get(path, params, mailto=""):
    params = dict(params)
    if mailto:
        params["mailto"] = mailto  # OpenAlex "polite pool": faster, more reliable
    last = None
    for attempt in range(3):
        resp = requests.get(f"{API}/{path}", params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        last = resp
        if resp.status_code in (429, 500, 502, 503):
            time.sleep(2 * (attempt + 1))
            continue
        break
    last.raise_for_status()


# ---------- menus ----------

def field_query(name):
    """Field name for web searches and text: empty when the person chose 'All fields'."""
    return "" if (name or "") in ("", ALL_FIELDS) else name


def get_subfields(field_id, mailto=""):
    """Return {name: id} for a field. Live from OpenAlex, static fallback for CS."""
    if not field_id:
        return {}
    try:
        data = api_get(
            "subfields",
            {"filter": f"field.id:{field_id}", "per-page": 100, "select": "id,display_name"},
            mailto,
        )
        found = {r["display_name"]: int(short_id(r["id"])) for r in data.get("results", [])}
        if found:
            return dict(sorted(found.items()))
    except Exception:
        pass
    return STATIC_SUBFIELDS.get(field_id, {})


def discover_institutions(country_code, region="", city="", mailto="", max_pages=3, limit=50):
    """Universities in a country, narrowed locally to a state/region and/or city."""
    out = []
    for page in range(1, max_pages + 1):
        data = api_get(
            "institutions",
            {
                "filter": f"country_code:{country_code},type:education",
                "sort": "works_count:desc",
                "per-page": 200,
                "page": page,
                "select": "id,display_name,geo,works_count",
            },
            mailto,
        )
        results = data.get("results", [])
        for inst in results:
            geo = inst.get("geo") or {}
            if region and region.lower() not in (geo.get("region") or "").lower():
                continue
            if city and city.lower() not in (geo.get("city") or "").lower():
                continue
            out.append(
                {
                    "id": short_id(inst["id"]),
                    "name": inst["display_name"],
                    "region": geo.get("region") or "",
                    "city": geo.get("city") or "",
                }
            )
        if len(results) < 200:
            break
    return out[:limit]


# ---------- papers ----------

def abstract_text(inverted_index):
    if not inverted_index:
        return ""
    by_pos = {}
    for word, positions in inverted_index.items():
        for p in positions:
            by_pos[p] = word
    return " ".join(by_pos[i] for i in sorted(by_pos))


# ---------- understanding the user's text ----------

# Acronym / term -> related phrases. A match on any of them counts as a match for your area.
SYNONYMS = {
    "slm": ["small language models", "language models", "efficient language models", "on-device language models",
            "model compression", "knowledge distillation"],
    "slms": ["small language models", "language models", "efficient language models", "knowledge distillation"],
    "small language model": ["language models", "efficient language models", "knowledge distillation"],
    "small language models": ["language models", "efficient language models", "knowledge distillation"],
    "llm": ["large language models", "language models", "foundation models", "natural language processing"],
    "llms": ["large language models", "language models", "foundation models", "natural language processing"],
    "large language model": ["language models", "foundation models", "natural language processing"],
    "large language models": ["language models", "foundation models", "natural language processing"],
    "language model": ["language models", "natural language processing", "transformers"],
    "language models": ["language models", "natural language processing", "transformers"],
    "nlp": ["natural language processing", "language models", "text understanding"],
    "rag": ["retrieval augmented generation", "retrieval", "language models"],
    "transformer": ["transformers", "attention", "language models"],
    "transformers": ["transformers", "attention", "language models"],
    "cv": ["computer vision", "image recognition"],
    "computer vision": ["image recognition", "object detection", "visual recognition"],
    "gnn": ["graph neural networks", "graph learning"],
    "rl": ["reinforcement learning", "decision making"],
    "dl": ["deep learning", "neural networks"],
    "ml": ["machine learning"],
    "ai": ["artificial intelligence", "machine learning"],
    "reliability": ["robustness", "trustworthy ai", "uncertainty", "hallucination", "safety"],
    "hallucination": ["factuality", "reliability", "trustworthy language models"],
    "robustness": ["reliability", "adversarial", "trustworthy ai"],
    "xai": ["explainable ai", "interpretability"],
    "federated": ["federated learning", "privacy preserving learning"],
    "quantization": ["model compression", "efficient inference"],
    "edge": ["on-device", "efficient inference", "tinyml"],
    "multimodal": ["vision language models", "multimodal learning"],
    "finance": ["financial", "trading", "forecasting"],
    "healthcare": ["medical", "clinical", "biomedical"],
}

_STOP = set("""a an the and or of to in on for with by from at as is are was were be been being this that these those it its
i we you they he she my our your their me us them using use used based via into over under about also can could would should
will may might do does did have has had not no yes than then so such very more most much many some any all each both other
work works worked working research study studies studied paper papers project projects interested interest want wish like
focus focusing focused mainly mostly currently recent recently new novel approach approaches method methods model models
data application applications problem problems task tasks field area areas topic topics develop developed developing
two three four five one first second third made make making build built building test tested testing how why what which
who where when while during after before between through across among toward towards limited small large high low""".split())
# note: "model(s)", "small", "large" are stop words only for keyword picking; phrases below keep them.


def expand_interest(text):
    """Add related phrases for acronyms and key terms found in the text, so related fields still match."""
    low = " " + re.sub(r"[^a-z0-9+ ]+", " ", text.lower()) + " "
    extra = []
    for term, rel in SYNONYMS.items():
        if f" {term} " in low:
            extra += rel
    seen, out = set(), []
    for x in extra:
        if x not in seen and x not in low:
            seen.add(x)
            out.append(x)
    return text + (". Related: " + ", ".join(out) if out else "")


def build_queries(text, max_queries=8):
    """Several SHORT searches. One long description would match almost nothing in the paper index."""
    low = " " + re.sub(r"[^a-z0-9+ ]+", " ", text.lower()) + " "
    queries = []
    # 1) one related phrase per recognised term (keeps different topics represented), then a few more
    firsts, rest = [], []
    for term, rel in SYNONYMS.items():
        if f" {term} " in low:
            firsts.append(rel[0])
            rest += rel[1:3]
    for x in firsts + rest:
        if x not in queries and len(queries) < 4:
            queries.append(x)
    # 2) the user's own wording: runs of meaningful words
    words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z\-]{2,}", text) if w.lower() not in _STOP]
    freq = {}
    for w in words:
        freq[w.lower()] = freq.get(w.lower(), 0) + 1
    top = [w for w, _ in sorted(freq.items(), key=lambda kv: -kv[1])][:9]
    for i in range(0, len(top), 3):
        q = " ".join(top[i:i + 3])
        if len(q.split()) >= 2:
            queries.append(q)
    # 3) the first few words as written
    queries.append(" ".join(text.split()[:6]))
    out, seen = [], set()
    for q in queries:
        k = q.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(q.strip())
    return out[:max_queries] or [text[:80]]


# ---------- spam and gibberish check ----------

_OK_SHORT = {"slm", "slms", "llm", "llms", "gpu", "gpus", "cpu", "bert", "gpt", "gpts", "cnn", "cnns", "rnn", "rnns",
             "lstm", "svm", "pca", "gan", "gans", "gnn", "gnns", "nlp", "rlhf", "sgd", "iot", "tcp", "html", "http",
             "sql", "nosql", "mlp", "vit", "vqa", "ocr", "asr", "tts", "xai", "dnn", "mcts", "fpga", "cuda", "lora",
             "qlora", "peft", "rags", "tpu", "tpus", "dbscan", "kmeans"} | set(SYNONYMS)


def _looks_like_gibberish(word):
    w = word.lower()
    if w in _OK_SHORT or len(w) <= 3:
        return False
    if len(w) > 24:
        return True
    vowels = sum(ch in "aeiouy" for ch in w)
    if vowels == 0 or (len(w) >= 5 and vowels / len(w) < 0.2):
        return True
    if re.search(r"[^aeiouy]{6,}", w) or re.search(r"(.)\1{3,}", w):
        return True
    return False


def specificity(text):
    """How many different meaningful words the text has (technical terms like AI, SLM, NLP count)."""
    low = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-']*", text or "")]
    return len({w for w in low if (w not in _STOP and len(w) > 2) or w in SYNONYMS})


def check_text(text, label="Your text", min_distinct=3):
    """Returns (ok, message). Rejects abusive language, keyboard mashing, repeated words and empty content."""
    if safety.contains_offensive(text or ""):
        return False, ("Please remove offensive or abusive language. This tool is for respectful academic outreach "
                       "to professors.")
    if re.search(r"\*{3,}", text or ""):
        return False, "Hidden words (***) found. Please rewrite your text without offensive words."
    if re.search(r"\*{3,}", text or ""):
        return False, "Offensive words were hidden with stars. Please rewrite this without them."
    words = re.findall(r"[A-Za-z][A-Za-z\-']*", text or "")
    if not words:
        return False, f"{label} has no readable words."
    long_words = [w for w in words if len(w) >= 4]
    bad = [w for w in long_words if _looks_like_gibberish(w)]
    if len(bad) >= 2 and len(bad) / max(1, len(long_words)) > 0.25:
        return False, (f"{label} looks like random typing (for example \"{bad[0][:20]}\"). "
                       "Please write a real research area, like: \"small language models for on-device question answering\".")
    low = [w.lower() for w in words]
    if len(low) >= 10 and len(set(low)) / len(low) < 0.45:
        return False, f"{label} repeats the same words. Please describe your work in your own words."
    meaningful = {w for w in low if w not in _STOP and len(w) > 2}
    if len(meaningful) < min_distinct:
        return False, (f"{label} needs more specific detail. Name the problem, the methods and the data, "
                       f"using at least {min_distinct} different meaningful words.")
    return True, ""


def _pull(interest, filters, pages, mailto):
    """`interest` is one query or a list of queries. Results are merged and de-duplicated."""
    queries = interest if isinstance(interest, (list, tuple)) else [interest]
    per_query = max(1, -(-pages // len(queries)))
    works, seen = [], set()
    for q in queries:
        for page in range(1, per_query + 1):
            data = api_get(
                "works",
                {"search": q, "filter": ",".join(filters), "per-page": 100, "page": page},
                mailto,
            )
            batch = data.get("results", [])
            for w in batch:
                if w["id"] not in seen:
                    seen.add(w["id"])
                    works.append(w)
            if len(batch) < 100:
                break
    return works


def fetch_works(interest, since_year, pages=3, mailto="", field_id=None,
                subfield_ids=(), inst_ids=(), country_code=None, universities_only=True):
    """Returns (works, notes). notes lists any filter that had to be dropped."""
    base = [f"from_publication_date:{since_year}-01-01", "has_abstract:true"]
    topic = []
    if subfield_ids:
        topic.append("primary_topic.subfield.id:" + "|".join(str(x) for x in subfield_ids))
    elif field_id:
        topic.append(f"primary_topic.field.id:{field_id}")
    kind = ["authorships.institutions.type:education"] if universities_only else []

    if inst_ids:
        place_sets = [
            [f"authorships.institutions.id:{'|'.join(inst_ids[i:i + 50])}"]
            for i in range(0, len(inst_ids), 50)
        ]
    elif country_code:
        place_sets = [[f"authorships.institutions.country_code:{country_code}"]]
    else:
        place_sets = [[]]

    notes, seen, works = [], set(), []
    for place in place_sets:
        # most specific first, then relax one filter at a time if OpenAlex rejects it
        attempts = [(base + place + kind + topic, "")]
        if topic:
            attempts.append((base + place + kind, "the field/subfield filter"))
        if kind:
            attempts.append((base + place + topic, "the universities-only filter"))
        attempts.append((base + place, "the field and universities-only filters"))
        batch, last_error = None, None
        for filters, dropped in attempts:
            try:
                batch = _pull(interest, filters, pages, mailto)
                if dropped:
                    notes.append(f"OpenAlex rejected {dropped}, so it was skipped.")
                break
            except requests.HTTPError as e:
                last_error = e
        if batch is None:
            raise last_error
        for w in batch:
            if w["id"] not in seen:
                seen.add(w["id"])
                works.append(w)
    return works, sorted(set(notes))


# ---------- ranking ----------

# ---------- why it matches ----------

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS as _SK_STOP

_EDGE_BAN = set(_SK_STOP) | {"work", "paper", "papers", "research", "study", "interested", "want", "using", "use",
                             "based", "new", "approach", "method", "methods", "problem", "related", "also", "like"}
_GENERIC_SOLO = {"model", "models", "learning", "data", "system", "systems", "network", "networks", "analysis",
                 "language", "training", "neural", "deep", "task", "tasks", "performance", "results", "application"}


def shared_terms(user_text, paper_text, limit=4):
    """Topic phrases that appear both in the user's text and in the paper (longest first)."""
    words = re.findall(r"[a-zA-Z][a-zA-Z\-]+", user_text.lower())
    paper = " " + re.sub(r"[^a-z\- ]+", " ", paper_text.lower()) + " "
    cands = {}
    for n in (3, 2, 1):
        for i in range(len(words) - n + 1):
            g = words[i:i + n]
            if g[0] in _EDGE_BAN or g[-1] in _EDGE_BAN:
                continue
            ph = " ".join(g)
            if n == 1 and (len(ph) < 5 or ph in _GENERIC_SOLO):
                continue
            if f" {ph} " in paper or (n == 1 and f" {ph}s " in paper):
                cands[ph] = n
    chosen = []
    for ph, n in sorted(cands.items(), key=lambda kv: (-kv[1], -len(kv[0]))):
        if any(ph in c for c in chosen):
            continue
        chosen.append(ph)
        if len(chosen) >= limit:
            break
    return chosen


# ---------- labs ----------

_LAB_WORD = re.compile(r"\b(lab|labs|laboratory|laboratories|group|centre|center|institute|initiative|studio)\b", re.I)
_LAB_SKIP = re.compile(r"^(department|dept|school|faculty|college|division|program|programme)\b|institute of technology|"
                       r"\buniversity\b|\bcollege\b|^research (group|center|centre|institute)$|"
                       r"^(group|lab|laboratory|center|centre|institute)$|@|\d{4,}", re.I)


def extract_labs(aff_counter, institution="", limit=2):
    """Lab / group / centre names found in the affiliation lines printed on this person's papers."""
    inst = _ascii(institution)
    found = Counter()
    names = {}
    for raw, n in aff_counter.items():
        for seg in re.split(r"[;,|]", raw):
            seg = re.sub(r"\s+", " ", seg).strip(" .-")
            if not (4 <= len(seg) <= 90) or not _LAB_WORD.search(seg) or _LAB_SKIP.search(seg):
                continue
            if inst and _ascii(seg) in inst:
                continue
            key = re.sub(r"^the\s+", "", seg.lower())
            found[key] += n
            names.setdefault(key, seg)
    out = []
    for key, n in found.most_common(limit * 2):
        if any(key in o["name"].lower() or o["name"].lower() in key for o in out):
            continue
        out.append({"name": names[key], "papers": n})
        if len(out) >= limit:
            break
    return out


_LAB_ANCHOR = re.compile(r"<a\b[^>]*?href=[\"']([^\"'#][^\"']*)[\"'][^>]*>(.*?)</a>", re.I | re.S)
_GENERIC_LAB = {"labs", "lab", "groups", "group", "research groups", "research group", "research labs", "our lab",
                "our group", "lab members", "group members", "the lab", "the group", "research centers",
                "research centres", "centers", "centres", "institutes", "join the lab", "join our lab",
                "lab website", "group website", "lab page", "skip to main content", "research labs and centers",
                "labs and centers", "laboratories", "research", "research institutes"}
_LEAD = re.compile(r"\b(?:I\s+(?:lead|direct|run|head|co-?direct|founded|co-?lead)(?:\s+the)?|(?i:director|head|co-?director|"
                   r"founder|leader|pi)\s+of(?:\s+the)?)\s+((?:[A-Z][\w&\-']*\s+){1,6}(?:Lab|Laboratory|Group|Center|Centre|Institute))")


def lab_from_page(page_html, page_url, name, inst_domain=""):
    """The lab or group a professor links to from their own page: {name, url, kind} or None."""
    src = page_html[:600000]
    best = None
    for m in _LAB_ANCHOR.finditer(src):
        text = html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))
        text = re.sub(r"\s+", " ", text).strip(" .:-|")
        if not (6 <= len(text) <= 70) or text.lower() in _GENERIC_LAB or not _LAB_WORD.search(text):
            continue
        if len(text.split()) < 2 or _LAB_SKIP.search(text):
            continue
        url = urljoin(page_url, html.unescape(m.group(1)))
        if not url.startswith("http") or url.rstrip("/") == page_url.rstrip("/"):
            continue
        best = {"name": text, "url": url}
        break
    plain = html.unescape(re.sub(r"<[^>]+>", " ", src))
    lead = _LEAD.search(re.sub(r"\s+", " ", plain))
    if not best and lead:
        best = {"name": lead.group(1).strip(), "url": ""}
    if not best:
        return None
    if best["url"]:
        host = base_domain(urlparse(best["url"]).hostname or "")
        best["kind"] = "University lab site" if (inst_domain and host == inst_domain) else "Own lab website"
    else:
        best["kind"] = "Led by this professor"
    return best


def rank_authors(interest, works, since_year, inst_ids=(), country_code=None, universities_only=True):
    if not works:
        return []

    texts = [
        f"{w.get('title') or ''}. {abstract_text(w.get('abstract_inverted_index'))}"
        for w in works
    ]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vec.fit_transform([interest] + texts)
    sims = cosine_similarity(matrix[0:1], matrix[1:]).ravel()

    wanted = set(inst_ids)
    authors = defaultdict(lambda: {"name": "", "inst": "", "inst_id": "", "papers": [],
                                   "aff": Counter(), "orgs": Counter()})

    for work, sim, ptext in zip(works, sims, texts):
        venue = (((work.get("primary_location") or {}).get("source")) or {}).get("display_name") or ""
        for a in work.get("authorships", []):
            author = a.get("author") or {}
            aid = author.get("id")
            if not aid:
                continue
            insts = [i for i in (a.get("institutions") or []) if i.get("id")]
            org_names = [i.get("display_name", "") for i in insts
                         if i.get("type") in ("company", "nonprofit", "facility", "government", "healthcare")]
            if universities_only:
                insts = [i for i in insts if i.get("type") in (None, "education")]
            if wanted:
                matched = [i for i in insts if short_id(i["id"]) in wanted]
            elif country_code:
                matched = [i for i in insts if i.get("country_code") == country_code]
            else:
                matched = insts
            if (wanted or country_code or universities_only) and not matched:
                continue
            for raw in a.get("raw_affiliation_strings") or []:
                authors[aid]["aff"][raw] += 1
            for n_ in org_names:
                authors[aid]["orgs"][n_] += 1
            label = matched[0]["display_name"] if matched else ""
            inst_id = short_id(matched[0]["id"]) if matched else ""
            weight = POSITION_WEIGHT.get(a.get("author_position", "middle"), 0.4)
            rec = authors[aid]
            rec["name"] = author.get("display_name", "")
            rec["inst"] = label or rec["inst"]
            rec["inst_id"] = inst_id or rec["inst_id"]
            rec["papers"].append(
                {
                    "title": work.get("title") or "",
                    "year": work.get("publication_year") or 0,
                    "url": work.get("doi") or work.get("id"),
                    "venue": venue,
                    "weighted": float(sim) * weight,
                    "sim": float(sim),
                    "text": ptext[:700],
                    "position": a.get("author_position", ""),
                }
            )

    this_year = date.today().year
    span = max(1, this_year - since_year)
    rows = []
    for aid, rec in authors.items():
        if not rec["papers"]:
            continue
        papers = sorted(rec["papers"], key=lambda p: p["weighted"], reverse=True)
        fit = sum(p["weighted"] for p in papers[:3]) / 3.0  # penalises one-hit matches
        latest = max(p["year"] for p in papers)
        recency = max(0.0, 1.0 - (this_year - latest) / span)
        volume = min(len(papers), 5) / 5.0
        rows.append(
            {
                "author_id": aid,
                "name": rec["name"],
                "institution": rec["inst"],
                "inst_id": rec["inst_id"],
                "raw_score": 0.7 * fit + 0.2 * recency * fit + 0.1 * volume * fit,
                "n_papers": len(papers),
                "n_senior": sum(1 for p in papers if p["position"] == "last"),
                "latest_year": latest,
                "best_sim": max(p["sim"] for p in papers),
                "why": shared_terms(interest, papers[0]["text"]),
                "labs": extract_labs(rec["aff"], rec["inst"]),
                "other_orgs": [n for n, _ in rec["orgs"].most_common(2) if n],
                "top_papers": papers[:3],
            }
        )
    rows.sort(key=lambda r: r["raw_score"], reverse=True)
    return rows


def fetch_author_stats(author_ids, mailto=""):
    stats, ids = {}, list(author_ids)
    for i in range(0, len(ids), 50):
        chunk = [short_id(a) for a in ids[i:i + 50]]
        data = api_get(
            "authors",
            {"filter": "openalex:" + "|".join(chunk), "per-page": 50,
             "select": "id,display_name,works_count,summary_stats,last_known_institutions,orcid"},
            mailto,
        )
        for a in data.get("results", []):
            cur = [i for i in (a.get("last_known_institutions") or []) if i.get("id")]
            stats[a["id"]] = {
                "h_index": (a.get("summary_stats") or {}).get("h_index") or 0,
                "works_count": a.get("works_count") or 0,
                "current_ids": {short_id(i["id"]) for i in cur},
                "current_countries": {i.get("country_code") for i in cur if i.get("country_code")},
                "orcid": (a.get("orcid") or "").rsplit("/", 1)[-1],
            }
    return stats


def finalize(rows, top, min_h, min_senior, mailto="", inst_ids=(), country_code=None):
    """Keep likely faculty still at a target place; scale scores to 0-100."""
    pool = rows[: max(top * 5, 60)]
    stats = fetch_author_stats([r["author_id"] for r in pool], mailto)
    wanted = set(inst_ids)
    kept = []
    for r in pool:
        s = stats.get(r["author_id"], {"h_index": 0, "works_count": 0, "orcid": "",
                                       "current_ids": set(), "current_countries": set()})
        r["h_index"], r["works_count"], r["orcid"] = s["h_index"], s["works_count"], s["orcid"]
        if wanted and s["current_ids"] and not (wanted & s["current_ids"]):
            continue  # paper label is outdated: they have moved
        if country_code and s["current_countries"] and country_code not in s["current_countries"]:
            continue
        if r["h_index"] >= min_h and r["n_senior"] >= min_senior:
            kept.append(r)
    kept = kept[:top]
    try:
        domains = fetch_institution_domains({r.get("inst_id") for r in kept}, mailto)
    except requests.RequestException:
        domains = {}
    for r in kept:
        r["inst_domain"] = domains.get(r.get("inst_id"), "")
    best = kept[0]["raw_score"] if kept else 1.0
    for i, r in enumerate(kept, 1):
        r["rank"] = i
        r["fit_score"] = round(100 * r["raw_score"] / best, 1) if best else 0.0
    return kept, len(pool) - len(kept)


def university_scores(rows):
    """Group professors by university for the fit chart."""
    groups = defaultdict(list)
    for r in rows:
        if r["institution"]:
            groups[r["institution"]].append(r)
    out = []
    for uni, profs in groups.items():
        profs = sorted(profs, key=lambda r: r["fit_score"], reverse=True)
        top = profs[:3]
        out.append(
            {
                "university": uni,
                "research_match": round(sum(p["fit_score"] for p in top) / len(top), 1),
                "professors": len(profs),
                "papers": sum(p["n_papers"] for p in profs),
                "best_professor": profs[0]["name"],
            }
        )
    out.sort(key=lambda u: (u["research_match"], u["professors"]), reverse=True)
    return out


def search(interest, *, since_year, pages=3, mailto="", field_id=None, subfield_ids=(),
           country_code=None, region="", city="", top=30, min_h=8, min_senior=1, universities_only=True):
    """One call for the UI. Returns a dict with rows, universities and notes."""
    ok, msg = check_text(interest, "Your description", min_distinct=0)
    if not ok:
        raise ValueError(msg)
    notes, inst_ids, inst_names = [], [], []
    if country_code and (region or city):
        insts = discover_institutions(country_code, region, city, mailto)
        if not insts:
            return {"rows": [], "universities": [], "dropped": 0, "n_papers": 0,
                    "searched_unis": [],
                    "notes": [f"No universities found in that place. Try the full name "
                              f"(for example 'New York', not 'NY'), or clear State and City."]}
        inst_ids = [i["id"] for i in insts]
        inst_names = [i["name"] for i in insts]
        notes.append(f"Searched {len(insts)} universities in that place (largest by research output).")
    queries = build_queries(interest)
    rank_text = expand_interest(interest)
    pages = max(pages, len(queries))  # at least one page per query
    cc = country_code if not inst_ids else None
    works, fnotes = fetch_works(queries, since_year, pages, mailto, field_id, subfield_ids, inst_ids, cc,
                                universities_only)
    notes += fnotes
    if len(works) < 30 and subfield_ids:
        more, _ = fetch_works(queries, since_year, pages, mailto, field_id, (), inst_ids, cc, universities_only)
        if len(more) > len(works):
            notes.append("Few papers matched your subfield, so the whole field was searched as well.")
            works = more
    if len(works) < 30:
        more, _ = fetch_works(queries, since_year, pages, mailto, field_id, (), inst_ids, cc, False)
        if len(more) > len(works):
            notes.append("Very few papers matched, so the filters were loosened (all subfields, all institutions).")
            works = more
    notes.append("Searched for: " + "; ".join(queries))
    ranked = rank_authors(rank_text, works, since_year, inst_ids, country_code if not inst_ids else None,
                          universities_only)
    rows, dropped = finalize(ranked, top, min_h, min_senior, mailto, inst_ids,
                             country_code if not inst_ids else None)
    best_sim = max((r["best_sim"] for r in ranked[:50]), default=0.0)
    return {"rows": rows, "universities": university_scores(rows), "dropped": dropped,
            "n_papers": len(works), "notes": notes, "searched_unis": inst_names, "best_sim": best_sim}


# ---------- browse universities (no research description needed) ----------

def _group_counts(filters, group_by, mailto=""):
    data = api_get("works", {"filter": ",".join(filters), "group_by": group_by}, mailto)
    return [(g.get("key", ""), g.get("key_display_name", ""), g.get("count", 0)) for g in data.get("group_by", [])]


def browse_universities(field_id, subfield_ids=(), country_code=None, region="", city="", since_year=None,
                        limit=20, mailto=""):
    """Universities that publish most in a field/subfield and place, with the subfields they are active in.

    This is research activity from recent papers. It is not an official list of PhD tracks.
    """
    since_year = since_year or date.today().year - 3
    notes = []
    base = [f"from_publication_date:{since_year}-01-01"]
    topic = []
    if subfield_ids:
        topic.append("primary_topic.subfield.id:" + "|".join(str(x) for x in subfield_ids))
    elif field_id:
        topic.append(f"primary_topic.field.id:{field_id}")
    counts = {}
    names = {}
    wanted = None
    if country_code and (region or city):
        insts = discover_institutions(country_code, region, city, mailto, limit=200)
        if not insts:
            return {"unis": [], "notes": ["No universities found in that place. Try the full name "
                                          "(for example 'New York', not 'NY'), or clear State and City."]}
        wanted = {i["id"] for i in insts}
        ids = [i["id"] for i in insts]
        for k in range(0, len(ids), 50):
            f = base + topic + ["authorships.institutions.id:" + "|".join(ids[k:k + 50])]
            for key, nm, n in _group_counts(f, "authorships.institutions.id", mailto):
                sid = short_id(key)
                if sid in wanted:
                    counts[sid] = counts.get(sid, 0) + n
                    names[sid] = nm
    else:
        place = [f"authorships.institutions.country_code:{country_code}"] if country_code else []
        for key, nm, n in _group_counts(base + topic + place + ["authorships.institutions.type:education"],
                                        "authorships.institutions.id", mailto):
            counts[short_id(key)] = n
            names[short_id(key)] = nm
    order = sorted(counts, key=lambda i: counts[i], reverse=True)[: max(limit * 3, 60)]
    info = {}
    for k in range(0, len(order), 50):
        data = api_get("institutions", {"filter": "openalex:" + "|".join(order[k:k + 50]), "per-page": 50,
                                        "select": "id,display_name,country_code,homepage_url,geo,type,works_count,cited_by_count,summary_stats"}, mailto)
        for i in data.get("results", []):
            info[short_id(i["id"])] = i
    unis = []
    for iid in order:
        i = info.get(iid)
        if not i or i.get("type") not in (None, "education"):
            continue
        if country_code and i.get("country_code") and i["country_code"] != country_code:
            continue
        geo = i.get("geo") or {}
        host = urlparse(i.get("homepage_url") or "").hostname or ""
        ss = i.get("summary_stats") or {}
        unis.append({"university": i.get("display_name") or names.get(iid, ""), "inst_id": iid, "papers": counts[iid],
                     "h_index": ss.get("h_index") or 0, "citedness": ss.get("2yr_mean_citedness") or 0,
                     "all_works": i.get("works_count") or 0,
                     "domain": base_domain(host) if host else "", "region": geo.get("region") or "",
                     "city": geo.get("city") or ""})
        if len(unis) >= limit:
            break

    def subs(u):
        try:
            g = _group_counts(base + ([f"primary_topic.field.id:{field_id}"] if field_id else [])
                              + [f"authorships.institutions.id:{u['inst_id']}"], "primary_topic.subfield.id", mailto)
        except requests.RequestException:
            g = []
        return [{"name": nm, "count": n} for _, nm, n in sorted(g, key=lambda x: -x[2])[:5] if nm]

    with ThreadPoolExecutor(max_workers=4) as ex:
        for u, sf in zip(unis, ex.map(subs, unis)):
            u["subfields"] = sf
    for n_, u in enumerate(unis, 1):
        u["rank"] = n_
    notes.append(f"Ranked by number of papers published since {since_year}. This shows where research is strongest, "
                 "not an official list of programs.")
    return {"unis": unis, "notes": notes}


def ranking_links(university, field_name=""):
    """Search links to the well-known official rankings. Gradvia does not copy their tables."""
    from urllib.parse import quote_plus as q
    f = f" {field_name}" if field_name else ""
    g = lambda text: "https://www.google.com/search?q=" + q(text)
    return [
        {"label": "QS ranking", "url": g(f"QS World University Rankings {university}{f}")},
        {"label": "Times Higher Education", "url": g(f"Times Higher Education ranking {university}{f}")},
        {"label": "US News", "url": g(f"US News Best Global Universities {university}{f}")},
        {"label": "ShanghaiRanking", "url": g(f"ShanghaiRanking ARWU {university}{f}")},
    ]


# ---------- places (state / city dropdowns) ----------

US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
    "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa",
    "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey",
    "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
    "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah",
    "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
]


def get_places(country_code, mailto="", max_pages=5):
    """{region: [cities]} for a country, built from its universities in OpenAlex."""
    places = defaultdict(set)
    try:
        for page in range(1, max_pages + 1):
            data = api_get(
                "institutions",
                {"filter": f"country_code:{country_code},type:education", "sort": "works_count:desc",
                 "per-page": 200, "page": page, "select": "id,geo"},
                mailto,
            )
            results = data.get("results", [])
            for inst in results:
                geo = inst.get("geo") or {}
                region, city = geo.get("region") or "", geo.get("city") or ""
                if region:
                    places[region].add(city) if city else places[region]
            if len(results) < 200:
                break
    except requests.RequestException:
        pass
    if country_code == "US":
        for st_name in US_STATES:
            places[st_name]  # make sure every state is selectable
    return {r: sorted(c) for r, c in sorted(places.items())}


# ---------- official email lookup ----------

UA = "PhDFinderBot/0.1 (research tool; reads public faculty pages)"
def get_brave_key():
    """Key from the BRAVE_API_KEY environment variable or a 'brave_key.txt' file next to the app."""
    import os
    k = os.environ.get("BRAVE_API_KEY", "").strip()
    if k:
        return k
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brave_key.txt")
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


BRAVE_MIN_INTERVAL = 1.1  # seconds between searches
_brave_lock = threading.Lock()
_brave_last = [0.0]


def _brave_throttle():
    with _brave_lock:
        wait = BRAVE_MIN_INTERVAL - (time.time() - _brave_last[0])
        if wait > 0:
            time.sleep(wait)
        _brave_last[0] = time.time()


def base_domain(host):
    host = (host or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    if len(labels) <= 2:
        return host
    if len(labels[-1]) == 2 and labels[-2] in {"ac", "co", "edu", "gov", "org", "com"}:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def fetch_institution_domains(inst_ids, mailto=""):
    ids = [i for i in inst_ids if i]
    out = {}
    for i in range(0, len(ids), 50):
        data = api_get(
            "institutions",
            {"filter": "openalex:" + "|".join(ids[i:i + 50]), "per-page": 50, "select": "id,homepage_url"},
            mailto,
        )
        for r in data.get("results", []):
            out[short_id(r["id"])] = base_domain(urlparse(r.get("homepage_url") or "").hostname or "")
    return out


def extract_emails(page_html):
    text = html.unescape(page_html or "")
    found = set(re.findall(r"mailto:([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", text, re.I))
    clean = re.sub(r"\s*[\(\[\{]\s*at\s*[\)\]\}]\s*", "@", text, flags=re.I)
    clean = re.sub(r"\s*[\(\[\{]\s*dot\s*[\)\]\}]\s*", ".", clean, flags=re.I)
    found |= set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", clean))
    return {e.lower().rstrip(".") for e in found}


def _ascii(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def pick_email(emails, name, domain=""):
    """Choose the address that looks like it belongs to this person (never a guess)."""
    parts = [p for p in re.split(r"[^a-z]+", _ascii(name)) if len(p) > 1]
    if not parts:
        return None
    first, last = parts[0], parts[-1]
    best, best_score = None, 0
    for e in emails:
        local, _, dom = e.partition("@")
        if domain and base_domain(dom) != domain:
            continue
        score = 0
        if last in local:
            score += 2
        if first in local and len(first) >= 4:
            score += 1
        if first[0] + last in local:
            score += 1
        if score >= 2 and score > best_score:
            best, best_score = e, score
    return best


# ---------- is the professor taking students? ----------

_NEG = [
    r"(?:\bnot|n't|no longer)\s+(?:currently\s+|presently\s+|actively\s+)?(?:accepting|taking|recruiting|looking for|seeking|admitting|hiring)\s+(?:any\s+)?(?:new\s+)?(?:ph\.?d\.?\s+|graduate\s+|doctoral\s+)?(?:students|applicants|advisees)",
    r"(?:unable|not able)\s+to\s+(?:take|accept|admit|supervise)\s+(?:any\s+)?(?:new\s+)?(?:students|advisees)",
    r"please\s+do\s+not\s+(?:email|contact)\s+me",
    r"do(?:es)?\s+not\s+(?:respond|reply)\s+to\s+(?:unsolicited|prospective)",
    r"no\s+(?:openings|positions|vacancies)\s+(?:are\s+)?(?:available|open)",
]
_POS = [
    r"(?:i am|i'm|we are|we're|currently|actively)\s+(?:currently\s+|actively\s+)?(?:looking for|recruiting|seeking|accepting|hiring|admitting|taking)\s+(?:\w+\s+){0,4}?(?:ph\.?d\.?|graduate|doctoral|students|applicants)",
    r"(?:ph\.?d\.?|graduate)\s+(?:student\s+)?(?:positions?|openings?|vacanc\w+)\s+(?:are\s+)?(?:available|open)",
    r"(?:openings?|positions?)\s+(?:for|available for)\s+(?:\w+\s+){0,3}(?:ph\.?d\.?|graduate|doctoral)",
    r"i\s+(?:will|plan to|expect to)\s+(?:be\s+)?(?:recruit|take|admit|accept)\w*\s+(?:\w+\s+){0,3}(?:students|ph\.?d)",
]
_INFO = [
    r"prospective\s+(?:ph\.?d\.?\s+|graduate\s+|doctoral\s+)?students?",
    r"(?:interested|interest)\s+in\s+(?:working|joining)\s+(?:with|in)\s+(?:me|my|our)",
    r"(?:join|joining)\s+(?:my|our)\s+(?:group|lab)",
]
_RANK = {"not_recruiting": 3, "recruiting": 2, "info": 1}


def page_text(page_html):
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", page_html[:600000])
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def recruiting_signal(page_html):
    """Returns {"status": recruiting | not_recruiting | info | unknown, "snippet": str}. Best effort, from page wording."""
    text = page_text(page_html).lower()
    for status, pats in (("not_recruiting", _NEG), ("recruiting", _POS), ("info", _INFO)):
        for pat in pats:
            m = re.search(pat, text)
            if m:
                a, b = max(0, m.start() - 70), min(len(text), m.end() + 90)
                return {"status": status, "snippet": ("..." + text[a:b].strip() + "...")}
    return {"status": "unknown", "snippet": ""}


# ---------- start term ----------

SEASONS = ("Spring", "Summer", "Fall")


def start_terms(today=None):
    """Chronological list of intake terms, from next Fall for four years (e.g. 'Fall 2027' ... 'Fall 2030')."""
    d = today or date.today()
    y = d.year if d.month <= 7 else d.year + 1   # before August, this year's Fall is still ahead
    out = [f"Fall {y}"]
    for yy in range(y + 1, y + 4):
        out += [f"Spring {yy}", f"Summer {yy}", f"Fall {yy}"]
    return out


_CYCLE_WORDS = re.compile(r"student|ph\.?d|prospective|admit|admission|position|opening|recruit|apply|application|"
                          r"openings|hiring|join", re.I)


def cycle_signal(page_html, term):
    """A sentence on the page that mentions the chosen start (e.g. 'Fall 2028') next to student/admission words."""
    if not term:
        return ""
    season, _, year = term.partition(" ")
    text = page_text(page_html)
    best = ""
    for sent in re.split(r"(?<=[.!?])\s+|\n+", text):
        if year not in sent or not _CYCLE_WORDS.search(sent) or len(sent) > 400:
            continue
        has_season = re.search(season if season != "Fall" else r"fall|autumn", sent, re.I)
        if has_season:
            return sent.strip()[:240]
        best = best or sent.strip()[:240]
    return best


def intern_signal(page_html):
    """A sentence on a professor or lab page that talks about interns or summer students, else ''."""
    pos = re.compile(r"\binterns?\b|internships?|summer (?:student|research|intern)|visiting student|research assistant|"
                     r"project students?|undergraduate researchers?|short[- ]term (?:visit|student)", re.I)
    ctx = re.compile(r"apply|open|welcome|position|looking|accept|seek|opportunit|contact|email|available|invite|hiring|join", re.I)
    text = page_text(page_html)
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        if 15 < len(s) < 350 and pos.search(s) and ctx.search(s):
            return s.strip()[:240]
    return ""


def find_official_email(name, university, domain="", brave_key="", start=""):
    """Read the professor's official page and return the email PUBLISHED there.

    Needs a Brave Search API key to find the page. Never guesses an address.
    """
    if not brave_key:
        return {"status": "no_key"}
    query = f'"{name}" {university} faculty' + (f" site:{domain}" if domain else "")
    try:
        _brave_throttle()
        r = requests.get(
            "https://api.search.brave.com/res/v1/web/search",
            params={"q": query, "count": 5},
            headers={"Accept": "application/json", "X-Subscription-Token": brave_key},
            timeout=20,
        )
        if r.status_code != 200:
            return {"status": "search_error", "detail": f"search service returned {r.status_code}"}
        urls = [x["url"] for x in (r.json().get("web") or {}).get("results", []) if x.get("url")]
    except requests.RequestException as e:
        return {"status": "search_error", "detail": str(e)}

    tried, photo, signal, sig_url, lab, cycle, intern = [], "", {"status": "unknown", "snippet": ""}, "", None, "", None
    for url in urls[:4]:
        host = urlparse(url).hostname or ""
        if domain and base_domain(host) != domain:
            continue
        tried.append(url)
        try:
            page = requests.get(url, headers={"User-Agent": UA}, timeout=15)
        except requests.RequestException:
            continue
        if page.status_code != 200:
            continue
        if not photo:
            photo = page_photo(page.text, url, name)
        if not cycle:
            cycle = cycle_signal(page.text, start)
        if not intern:
            _s = intern_signal(page.text)
            if _s:
                intern = {"text": _s, "url": url}
        if not lab:
            lab = lab_from_page(page.text, url, name, domain or base_domain(host))
        sg = recruiting_signal(page.text)
        if _RANK.get(sg["status"], 0) > _RANK.get(signal["status"], 0):
            signal, sig_url = sg, url
        email = pick_email(extract_emails(page.text[:600000]), name, domain or base_domain(host))
        if email:
            return {"status": "found", "email": email, "source": url, "photo": photo, "lab": lab, "cycle": cycle,
                    "intern": intern, "recruiting": dict(signal, source=sig_url)}
    return {"status": "not_found", "pages": tried, "photo": photo, "lab": lab, "cycle": cycle,
            "intern": intern, "recruiting": dict(signal, source=sig_url)}


_BAD_IMG = re.compile(r"logo|banner|default|placeholder|icon|sprite|header|hero|campus|building|favicon|\.svg|\.gif", re.I)


def page_photo(page_html, page_url, name):
    """A photo of THIS person from their official page, or "". Needs the name in the alt text or file name."""
    parts = [p for p in re.split(r"[^a-z]+", _ascii(name)) if len(p) > 1]
    if not parts:
        return ""
    last, first = parts[-1], parts[0]
    for m in re.finditer(r"<img\b[^>]*>", page_html[:600000], re.I):
        tag = m.group(0)
        src = re.search(r'\bsrc=["\']([^"\']+)', tag, re.I)
        if not src:
            continue
        alt = re.search(r'\balt=["\']([^"\']*)', tag, re.I)
        label = _ascii((alt.group(1) if alt else "") + " " + src.group(1))
        if last in label and (first in label or first[0] + last in label) and not _BAD_IMG.search(src.group(1)):
            url = urljoin(page_url, html.unescape(src.group(1)))
            if url.startswith("http"):
                return url
    og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', page_html[:200000], re.I)
    title = re.search(r"<title[^>]*>(.*?)</title>", page_html[:200000], re.I | re.S)
    if og and title and last in _ascii(title.group(1)) and first in _ascii(title.group(1)) \
            and not _BAD_IMG.search(og.group(1)):
        url = urljoin(page_url, html.unescape(og.group(1)))
        return url if url.startswith("http") else ""
    return ""


def wikipedia_photo(name, university=""):
    """Photo from Wikipedia, only when the article is clearly about this academic."""
    parts = [p for p in re.split(r"[^a-z]+", _ascii(name)) if len(p) > 1]
    if len(parts) < 2:
        return ""
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", params={
            "action": "query", "format": "json", "generator": "search", "gsrlimit": 3,
            "gsrsearch": f'"{name}" {university}', "prop": "pageimages|extracts",
            "piprop": "thumbnail", "pithumbsize": 240, "exintro": 1, "explaintext": 1, "exsentences": 3,
        }, headers={"User-Agent": UA}, timeout=15)
        pages = (r.json().get("query") or {}).get("pages", {}).values() if r.status_code == 200 else []
    except (requests.RequestException, ValueError):
        return ""
    uni_words = [w for w in re.split(r"[^a-z]+", _ascii(university)) if len(w) > 3 and w not in ("university", "institute", "college")]
    for pg in sorted(pages, key=lambda x: x.get("index", 9)):
        title = _ascii(pg.get("title", ""))
        text = _ascii(pg.get("extract", ""))
        thumb = (pg.get("thumbnail") or {}).get("source")
        if not thumb or parts[0] not in title or parts[-1] not in title:
            continue
        academic = re.search(r"professor|computer scientist|researcher|scientist|academic|engineer|mathematician", text)
        at_uni = any(w in text for w in uni_words)
        if academic and at_uni:
            return thumb
    return ""


# ---------- contact details ----------

def orcid_contact(orcid_id):
    """Public email and websites from a researcher's ORCID record (no key needed)."""
    out = {"email": "", "urls": []}
    if not orcid_id:
        return out
    try:
        r = requests.get(f"https://pub.orcid.org/v3.0/{orcid_id}/person",
                         headers={"Accept": "application/json", "User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return out
        data = r.json()
        for e in ((data.get("emails") or {}).get("email") or []):
            if e.get("email"):
                out["email"] = e["email"].lower()
                break
        for u in ((data.get("researcher-urls") or {}).get("researcher-url") or []):
            url = (u.get("url") or {}).get("value")
            if url:
                out["urls"].append({"label": u.get("url-name") or "Website", "url": url})
    except (requests.RequestException, ValueError):
        pass
    return out


def contact_links(name, university, domain="", orcid="", author_id=""):
    """Places to reach a professor. Always available, no key needed."""
    q = quote_plus(f'"{name}" {university}' + (f" site:{domain}" if domain else " faculty"))
    links = [
        {"label": "Official page", "url": f"https://www.google.com/search?q={q}"},
        {"label": "LinkedIn", "url": "https://www.linkedin.com/search/results/people/?keywords="
                                      + quote_plus(f"{name} {university}")},
        {"label": "Google Scholar", "url": "https://scholar.google.com/citations?view_op=search_authors&mauthors="
                                           + quote_plus(f"{name} {university}")},
        {"label": "DBLP", "url": "https://dblp.org/search?q=" + quote_plus(name)},
    ]
    if orcid:
        links.append({"label": "ORCID", "url": f"https://orcid.org/{orcid}"})
    if author_id:
        links.append({"label": "OpenAlex", "url": f"https://openalex.org/{short_id(author_id)}"})
    return links


# ---------- funding and career stage ----------

def nsf_funding(name, institution):
    """Active US National Science Foundation awards where this person is a PI. None if none found (or not US)."""
    parts = [p for p in re.split(r"[^A-Za-z]+", _ascii(name).title()) if len(p) > 1]
    if len(parts) < 2:
        return None
    try:
        r = requests.get("https://api.nsf.gov/services/v1/awards.json", params={
            "piFirstName": parts[0], "piLastName": parts[-1], "expDateStart": date.today().strftime("%m/%d/%Y"),
            "printFields": "id,title,startDate,expDate,awardeeName,fundsObligatedAmt", "rpp": 25,
        }, headers={"User-Agent": UA}, timeout=20)
        if r.status_code != 200:
            return None
        awards = (r.json().get("response") or {}).get("award") or []
    except (requests.RequestException, ValueError):
        return None
    words = [w for w in re.split(r"[^a-z]+", _ascii(institution)) if len(w) > 3 and w not in ("university", "institute", "college", "state")]
    mine = [a for a in awards if any(w in _ascii(a.get("awardeeName", "")) for w in words)] if words else []
    if not mine:
        return None
    def amt(a):
        try:
            return int(a.get("fundsObligatedAmt") or 0)
        except ValueError:
            return 0
    mine.sort(key=lambda a: a.get("expDate", ""), reverse=True)
    top = mine[0]
    return {"count": len(mine), "total": sum(amt(a) for a in mine), "title": top.get("title", ""),
            "ends": top.get("expDate", ""), "url": f"https://www.nsf.gov/awardsearch/showAward?AWD_ID={top.get('id', '')}"}


def career_info(author_id, mailto=""):
    """Years since the first indexed paper (a rough proxy for career stage)."""
    try:
        data = api_get("works", {"filter": f"authorships.author.id:{short_id(author_id)}",
                                 "sort": "publication_date:asc", "per-page": 1, "select": "publication_year"}, mailto)
        first = (data.get("results") or [{}])[0].get("publication_year")
    except requests.RequestException:
        return None
    if not first:
        return None
    years = date.today().year - int(first)
    label = "Early-career" if years <= 12 else "Mid-career" if years <= 24 else "Senior"
    return {"first_year": int(first), "years": years, "label": label}


def enrich_contacts(rows, brave_key="", on_progress=None, mailto="", start=""):
    """{author_id: {email, source, status, detail, urls}} for every professor.

    Order: ORCID public email first, then the official page (needs a search key).
    """
    results = {}

    def one(r):
        out = {"email": "", "source": "", "status": "not_found", "detail": "", "urls": [], "photo": "",
               "recruiting": {"status": "unknown", "snippet": "", "source": ""}, "funding": None, "career": None,
               "lab": None, "cycle": "", "intern": None}
        oc = orcid_contact(r.get("orcid", ""))
        out["urls"] = oc["urls"]
        if oc["email"]:
            out.update(email=oc["email"], source=f"https://orcid.org/{r['orcid']}",
                       status="found", detail="ORCID public record")
        if brave_key:
            f = find_official_email(r["name"], r["institution"], r.get("inst_domain", ""), brave_key, start)
            out["photo"] = f.get("photo", "")
            out["recruiting"] = f.get("recruiting") or out["recruiting"]
            out["lab"] = f.get("lab")
            out["cycle"] = f.get("cycle", "")
            out["intern"] = f.get("intern")
            if not out["email"]:
                if f["status"] == "found":
                    out.update(email=f["email"], source=f["source"], status="found", detail="Official page")
                else:
                    out["status"] = f["status"]
                    out["detail"] = f.get("detail", "")
        elif not out["email"]:
            out["status"] = "no_key"
        if not out["photo"]:
            out["photo"] = wikipedia_photo(r["name"], r["institution"])
        if (r.get("inst_domain") or "").endswith(".edu"):
            out["funding"] = nsf_funding(r["name"], r["institution"])
        out["career"] = career_info(r["author_id"], mailto)
        return r["author_id"], out

    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for aid, out in ex.map(one, rows):
            results[aid] = out
            done += 1
            if on_progress:
                on_progress(done, len(rows))
    return results


# ---------- email drafts ----------

def draft_email(goal, prof_name, paper_title, *, your_name="[Your name]",
                your_background="[one line about your studies and work]",
                period="mid-May to July", cycle="Fall 2027"):
    last = prof_name.split()[-1] if prof_name else "[Name]"
    paper = paper_title.strip().rstrip(".") if paper_title else "[one of their recent papers]"
    if goal == "Internship":
        subject = f"Research internship inquiry ({period})"
        body = (
            f"Dear Professor {last},\n\n"
            f"I am {your_name}. {your_background}\n\n"
            f"I read your recent paper \"{paper}\" and found it closely related to my interests. "
            f"I would like to ask if you have openings for a research intern from {period}. "
            f"I can work on [specific part of their topic] and I am happy to share my CV and a short summary of my past work.\n\n"
            f"Thank you for your time.\n\nBest regards,\n{your_name}"
        )
    else:
        subject = f"Prospective PhD student ({cycle}) - interest in your research"
        body = (
            f"Dear Professor {last},\n\n"
            f"I am {your_name}. {your_background}\n\n"
            f"I read your recent paper \"{paper}\" and would like to work on [specific question related to it]. "
            f"I plan to apply for the {cycle} PhD intake and wanted to ask if you expect to take new students. "
            f"I have attached my CV and can send a short summary of my research.\n\n"
            f"Thank you for your time.\n\nBest regards,\n{your_name}"
        )
    return subject, body
