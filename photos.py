"""Real photos for the sliding banner: campuses, labs and academic life, from Wikimedia Commons.

Photos are looked up live (nothing is stored in the app) and cached in a small file for a week.
Every photo is free to reuse; the banner shows the place name and credits Wikimedia Commons.
If nothing can be loaded the page simply uses its plain design.
"""
import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests

API = "https://commons.wikimedia.org/w/api.php"
UA = "Gradvia/0.1 (https://github.com/Gaurav2005-gif/gradvia; educational research tool) python-requests"
CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo_cache.json")
CACHE_DAYS = 7

# (search words, label shown on the photo, words that must appear in the file name)
def _u(name, *must):
    return (f"{name} campus", name, list(must) or [name.split()[0].lower()])


UNIS = [
    _u("Columbia University", "columbia"), _u("Cornell University", "cornell"), _u("Yale University", "yale"),
    _u("Harvard University", "harvard"), _u("Princeton University", "princeton"), _u("Stanford University", "stanford"),
    _u("MIT", "mit", "massachusetts"), _u("University of California Berkeley", "berkeley", "sather"),
    _u("Carnegie Mellon University", "carnegie", "cmu"), _u("University of Michigan", "michigan"),
    _u("University of Washington", "washington"), _u("Georgia Tech", "georgia", "tech"),
    _u("University of Texas at Austin", "texas", "austin"), _u("UCLA", "ucla", "royce"),
    _u("UC San Diego", "ucsd", "geisel", "diego"), _u("University of Pennsylvania", "pennsylvania", "penn"),
    _u("Johns Hopkins University", "hopkins"), _u("Duke University", "duke"), _u("University of Chicago", "chicago"),
    _u("Northwestern University", "northwestern"), _u("New York University", "nyu", "new york"),
    _u("Purdue University", "purdue"), _u("University of Illinois Urbana-Champaign", "illinois", "urbana", "uiuc"),
    ("Technical University of Munich", "Technical University of Munich", ["munich", "tum", "münchen", "garching"]),
    ("University of Oxford", "University of Oxford", ["oxford", "radcliffe"]),
    ("University of Cambridge", "University of Cambridge", ["cambridge", "king"]),
    ("ETH Zurich main building", "ETH Zurich", ["eth", "zurich", "zürich"]), _u("EPFL", "epfl"),
    _u("Imperial College London", "imperial"), ("University College London main building", "University College London", ["ucl", "london"]),
    ("University of Edinburgh Old College", "University of Edinburgh", ["edinburgh"]), _u("Heidelberg University", "heidelberg"),
    ("LMU Munich main building", "LMU Munich", ["lmu", "munich", "ludwig"]), _u("RWTH Aachen", "rwth", "aachen"),
    _u("TU Delft", "delft"), _u("KTH Royal Institute of Technology", "kth"), _u("University of Copenhagen", "copenhagen"),
    _u("Sorbonne University", "sorbonne"), _u("National University of Singapore", "singapore", "nus"),
    _u("Nanyang Technological University", "nanyang", "ntu"), _u("Tsinghua University", "tsinghua"),
    _u("Peking University", "peking", "beijing"), ("University of Tokyo Yasuda Auditorium", "University of Tokyo", ["tokyo", "yasuda"]),
    _u("Kyoto University", "kyoto"), _u("KAIST", "kaist"), _u("Seoul National University", "seoul", "snu"),
    _u("University of Hong Kong", "hong kong", "hku"), _u("HKUST", "hkust", "science and technology"),
    _u("University of Toronto", "toronto"), _u("McGill University", "mcgill"), _u("University of British Columbia", "british columbia", "ubc"),
    _u("University of Melbourne", "melbourne"), _u("University of Sydney", "sydney"), _u("Australian National University", "australian national", "anu"),
    _u("IIT Bombay", "iit", "bombay", "powai"), _u("IIT Delhi", "iit", "delhi"), _u("Indian Institute of Science Bangalore", "iisc", "indian institute of science"),
    _u("IIT Madras", "iit", "madras"),
]

LABS = [
    ("robotics laboratory", "Robotics lab", ["robot"]), ("chemistry laboratory students", "Chemistry lab", ["chemistry", "chemical", "laborator"]),
    ("biology laboratory pipette", "Biology lab", ["biolog", "pipette", "laborator", "lab"]),
    ("MIT Stata Center CSAIL", "MIT CSAIL", ["stata", "csail"]), ("cleanroom semiconductor", "Cleanroom", ["clean", "semiconductor", "wafer"]),
    ("computer science laboratory students", "Computer lab", ["computer", "laborator", "lab"]),
    ("3D printing laboratory", "3D printing lab", ["3d", "print"]), ("electronics laboratory oscilloscope", "Electronics lab", ["electronic", "oscilloscope"]),
    ("physics laboratory experiment", "Physics lab", ["physics", "laborator", "experiment"]),
    ("wet lab researcher", "Research lab", ["laborator", "lab", "researcher"]), ("machine learning GPU cluster", "GPU cluster", ["gpu", "cluster", "server"]),
    ("materials science laboratory", "Materials lab", ["material"]), ("optics laboratory laser", "Optics lab", ["optic", "laser"]),
    ("mechanical engineering workshop", "Engineering workshop", ["workshop", "engineering", "mechanical"]),
    ("biomedical engineering laboratory", "Biomedical lab", ["biomedical", "laborator"]),
    ("drone laboratory flight arena", "Drone lab", ["drone", "quadcopter", "uav"]),
    ("human computer interaction laboratory", "HCI lab", ["interaction", "hci", "laborator"]),
    ("neuroscience laboratory", "Neuroscience lab", ["neuro", "brain", "laborator"]),
    ("quantum computing laboratory", "Quantum lab", ["quantum"]), ("environmental science laboratory", "Environmental lab", ["environment", "laborator"]),
    ("supercomputer data center", "Supercomputer", ["supercomputer", "computer", "data"]),
    ("autonomous vehicle research laboratory", "Autonomous vehicles", ["autonomous", "vehicle", "self-driving", "car"]),
]

DISCOVERY = [
    ("scanning electron microscope", "Electron microscope", ["microscope"]), ("optical microscope laboratory", "Microscope", ["microscope"]),
    ("radio telescope observatory", "Radio telescope", ["telescope", "radio", "observatory"]),
    ("astronomical observatory dome", "Observatory", ["observatory", "dome"]), ("CERN particle detector", "CERN", ["cern", "detector", "atlas", "cms"]),
    ("mathematical equations blackboard", "Mathematics", ["blackboard", "chalkboard", "equation", "math"]),
    ("DNA double helix model", "DNA model", ["dna", "helix"]), ("protein structure model crystal", "Protein crystal", ["protein", "crystal"]),
    ("scientific conference auditorium", "Research conference", ["conference", "symposium", "auditorium"]),
    ("telescope night sky Milky Way", "Night sky", ["milky", "telescope", "night"]), ("particle accelerator tunnel", "Particle accelerator", ["accelerator", "synchrotron", "collider"]),
    ("neutron star supercomputer simulation", "Simulation", ["simulation", "supercomputer"]), ("old library books stacks", "Books", ["library", "books"]),
    ("spectrometer laboratory", "Spectrometer", ["spectrometer", "nmr"]), ("fusion reactor tokamak", "Fusion research", ["tokamak", "fusion", "iter"]),
    ("coral reef marine biology research", "Marine research", ["coral", "reef", "marine"]),
    ("Antarctic research station", "Polar research", ["antarctic", "polar", "arctic"]), ("fossil excavation palaeontology", "Palaeontology", ["fossil", "excavation", "paleo"]),
]

SETS = {"University programs": UNIS, "Internship": LABS, "PhD": DISCOVERY}

_BAD = re.compile(r"logo|seal|\bmap\b|flag|coat of|diagram|floor ?plan|signature|crest|emblem|poster|screenshot|plaque|"
                  r"banner|\bicon|portrait|graduation|commencement|stamp|\bsign\b|lecture notes|statue of|envelope|postcard|\bcover\b|"
                  r"timeline|infographic|\bchart|graph\b|schem|illustration|drawing|\bscan|document|\bletter|collage|\bslide|\btable\b|"
                  r"constellation|satellites|\bart\b|painting|\bsvg|drawn|sketch|brochure|newspaper|\bmap", re.I)


def _clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def _get(params):
    """One Commons request with a polite retry when the server says 'slow down' (HTTP 429/5xx)."""
    for attempt in range(3):
        try:
            r = requests.get(API, params=params, headers={"User-Agent": UA}, timeout=12)
        except Exception:
            time.sleep(0.6 * (attempt + 1))
            continue
        if r.status_code == 200:
            return r
        if r.status_code in (429, 500, 502, 503, 504):
            try:
                wait = min(float(r.headers.get("Retry-After", "")), 4)
            except Exception:
                wait = 0.8 * (attempt + 1)
            time.sleep(wait)
            continue
        return None
    return None


def find_photo(query, must=(), curated_first=False):
    """The best landscape photo for a search, or None. Looks in Commons' curated 'Quality images' and
    'Featured pictures' first (real, sharp photographs), then in everything else. Never raises."""
    order = ['incategory:"Quality images"', 'incategory:"Featured pictures on Wikimedia Commons"', ""]
    if not curated_first:      # campuses and labs: plain search first (fewer requests), curated only as a fallback
        order = ["", order[0]]
    for extra in order:
        ph = _find(f"{query} {extra}".strip(), must)
        if ph:
            return ph
    return None


def _find(query, must=()):
    r = _get({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": 25, "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1400})
    if r is None:
        return None
    try:
        pages = sorted(((r.json().get("query") or {}).get("pages") or {}).values(), key=lambda p: p.get("index", 99))
    except Exception:
        return None
    for pg in pages:
        try:
            ii = pg["imageinfo"][0]
            title = pg.get("title", "")
            w, h = ii.get("width", 0), ii.get("height", 0)
            if ii.get("mime") != "image/jpeg" or w < 1600 or h < 900 or w / max(h, 1) < 1.35 or w / max(h, 1) > 2.4:
                continue
            low = title.lower()
            if _BAD.search(low) or (must and not any(m in low for m in must)):
                continue
            meta = ii.get("extmetadata") or {}
            return {"url": ii.get("thumburl") or ii["url"], "page": ii.get("descriptionshorturl") or ii.get("descriptionurl", ""),
                    "credit": _clean((meta.get("Artist") or {}).get("value", ""))[:50],
                    "license": _clean((meta.get("LicenseShortName") or {}).get("value", ""))[:20]}
        except Exception:
            continue
    return None


def _read_cache():
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


CACHE_VERSION = 4
POOL = 24          # photos fetched per mode (a random sample of the full list)
_COOLDOWN = {}     # mode -> time before which we do not try again after a failed fetch


def slides(mode):
    """List of {url, label, page, credit, license} for a mode. Empty list if nothing could be loaded."""
    mode = mode if mode in SETS else "PhD"
    cache = _read_cache()
    if cache.get("v") != CACHE_VERSION:
        cache = {"v": CACHE_VERSION}
    hit = cache.get(mode)
    if hit and time.time() - hit.get("t", 0) < CACHE_DAYS * 86400 and len(hit.get("items", [])) >= 3:
        return hit["items"]
    if time.time() < _COOLDOWN.get(mode, 0):
        return []
    todo = list(SETS[mode])
    random.shuffle(todo)
    todo = todo[:POOL]

    def one(s):
        time.sleep(random.random() * 0.4)
        return find_photo(s[0], s[2], curated_first=(mode == "PhD"))

    with ThreadPoolExecutor(max_workers=6) as ex:
        found = list(ex.map(one, todo))
    items = [dict(ph, label=s[1]) for ph, s in zip(found, todo) if ph]
    if len(items) >= 3:
        cache[mode] = {"t": time.time(), "items": items}
        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(cache, f)
        except Exception:
            pass
        return items
    _COOLDOWN[mode] = time.time() + 120
    return []


# ---- non-blocking use from the app: the page opens at once, photos arrive when ready ----
import threading

_RUNNING = {}


def _worker(mode):
    try:
        slides(mode)
    finally:
        _RUNNING.pop(mode, None)


def slides_nowait(mode):
    """Cached photos if we have them; otherwise start loading in the background and return [].
    Never blocks the page."""
    mode = mode if mode in SETS else "PhD"
    cache = _read_cache()
    hit = cache.get(mode) if cache.get("v") == CACHE_VERSION else None
    if hit and time.time() - hit.get("t", 0) < CACHE_DAYS * 86400 and len(hit.get("items", [])) >= 3:
        return hit["items"]
    if mode not in _RUNNING and time.time() >= _COOLDOWN.get(mode, 0):
        _RUNNING[mode] = True
        threading.Thread(target=_worker, args=(mode,), daemon=True).start()
    return []


def loading(mode):
    """True while photos for this mode are still being fetched."""
    return mode in _RUNNING
