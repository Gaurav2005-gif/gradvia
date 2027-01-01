"""Shared look: CSS and small HTML components."""
import html
from urllib.parse import quote

import streamlit as st

CSS = """
<style>
#MainMenu, footer, [data-testid="stToolbar"] {visibility: hidden;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(circle at 8% 4%, #FFE9A8 0, transparent 28%),
    radial-gradient(circle at 95% 8%, #D9CCFF 0, transparent 30%),
    radial-gradient(circle at 80% 60%, #CFF3E6 0, transparent 26%),
    #FFFDF8;}
.block-container {max-width: 1180px; padding-top: 1.2rem; padding-bottom: 1.5rem;}
.stElementContainer:has(iframe[height="0"]) {position:absolute; height:0; margin:0; overflow:hidden;}
html, body, [class*="css"] {font-family: Inter, "Segoe UI", system-ui, sans-serif; color:#1F2340;}

.nav {display:flex; align-items:center; justify-content:space-between; padding:6px 2px 14px;}
.brand {display:flex; align-items:center; gap:10px; font-weight:800; font-size:1.2rem; color:#1F2340;}
.logo {width:38px; height:38px; border-radius:12px; display:grid; place-items:center; font-size:20px;
       background:#FFD84D; box-shadow:0 4px 0 #E5B800; transform:rotate(-6deg);}
.pill {border:2px solid #1F2340; color:#1F2340; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:600; background:#fff;}

.hero {text-align:center; padding:30px 10px 22px; position:relative;}
.hero h1 {font-size:3.1rem; line-height:1.1; margin:0 0 14px; font-weight:800; letter-spacing:-1px; color:#1F2340;}
.grad {color:#6D4AFF; background:linear-gradient(transparent 62%, #FFD84D 62%);}
.hero p {color:#4B5275; font-size:1.1rem; max-width:680px; margin:0 auto;}
.sticker {position:absolute; font-size:2.6rem; filter:drop-shadow(0 4px 0 rgba(31,35,64,.12));}
.s1 {left:4%; top:22px; transform:rotate(-14deg);} .s2 {left:6%; top:200px; transform:rotate(10deg); font-size:2rem;}
.s3 {right:5%; top:16px; transform:rotate(12deg);}  .s4 {right:7%; top:210px; transform:rotate(-8deg); font-size:2rem;}
.s5 {left:1%; top:100px; transform:rotate(6deg); font-size:2rem;} .s6 {right:1%; top:110px; transform:rotate(-12deg); font-size:2rem;}
.steps {display:flex; justify-content:center; gap:14px; flex-wrap:wrap; margin:24px 0 6px;}
.step {background:#fff; border:2px solid #1F2340; border-radius:14px; padding:9px 16px; color:#1F2340;
       font-size:.92rem; font-weight:600; box-shadow:0 4px 0 #1F2340;}
.step b {display:inline-grid; place-items:center; width:22px; height:22px; border-radius:50%; background:#6D4AFF;
         color:#fff; margin-right:8px; font-size:.8rem;}

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] .formmark) {
  background:#fff; border:2px solid #1F2340; border-radius:22px; padding:10px 16px;
  box-shadow:0 8px 0 #1F2340;}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .formmark) {
  background:rgba(255,255,255,.97) !important; border:2px solid #1F2340 !important; border-radius:22px !important;
  padding:18px 20px !important; box-shadow:0 8px 0 #1F2340;}
.formtitle {font-size:1.3rem; font-weight:800;}
.formsub {color:#5A6285; font-size:.92rem; margin-bottom:8px;}
.mic-hint {display:none; color:#5A6285; font-size:.82rem; margin:-4px 0 6px;}
@media (pointer:coarse) {.mic-hint {display:block;}}
.stButton>button[kind="primary"], .stFormSubmitButton>button[kind="primary"] {
  background:#6D4AFF; border:2px solid #1F2340; color:#fff; font-weight:800; padding:.7rem 1rem;
  border-radius:14px; font-size:1.05rem; box-shadow:0 4px 0 #1F2340;}
.stButton>button[kind="primary"]:hover {background:#5B3AE6; color:#fff; border-color:#1F2340;}
.stButton>button[kind="secondary"] {border:2px solid #1F2340; border-radius:12px; font-weight:700; color:#1F2340; background:#fff;}

.trust {display:flex; justify-content:center; gap:26px; flex-wrap:wrap; color:#4B5275; font-size:.88rem; margin-top:28px; font-weight:500;}

.rhead h1 {font-size:2.2rem; margin:0; font-weight:800; letter-spacing:-.5px; color:#1F2340;}
.chips {display:flex; gap:8px; flex-wrap:wrap; margin:10px 0 4px;}
.chip {background:#fff; border:2px solid #1F2340; color:#1F2340; border-radius:999px; padding:3px 12px; font-size:.8rem;}
.chip b {color:#6D4AFF;}

.tiles {display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:16px 0 8px;}
.tile {border:2px solid #1F2340; border-radius:16px; padding:14px 18px; box-shadow:0 4px 0 #1F2340;}
.tile:nth-child(1) {background:#E6DEFF;} .tile:nth-child(2) {background:#FFF0B8;}
.tile:nth-child(3) {background:#CFF3E6;} .tile:nth-child(4) {background:#FFD9D0;}
.tile .n {font-size:2rem; font-weight:800; color:#1F2340;}
.tile .l {color:#3F4668; font-size:.84rem; font-weight:600;}

.card {background:#fff; border:2px solid #1F2340; border-radius:18px; padding:18px 20px; margin:14px 0 4px;
       box-shadow:0 5px 0 #1F2340;}
.ctop {display:flex; gap:14px; align-items:center;}
.avatar {position:relative; overflow:hidden; width:54px; height:54px; border-radius:50%; display:grid; place-items:center; font-weight:800;
         font-size:1.1rem; color:#1F2340; flex:none; border:2px solid #1F2340;}
.avatar .ph {position:absolute; inset:0; background-size:cover; background-position:center top;}
.ulogo {width:22px; height:22px; border-radius:6px; background:#fff; border:1.5px solid #1F2340; padding:2px;
        object-fit:contain; vertical-align:middle; margin-right:7px; box-sizing:border-box;}
.cuni {display:flex; align-items:center;}
.unis {display:flex; gap:12px; overflow-x:auto; padding:6px 4px 12px; margin:6px 0 4px;}
.ucard {flex:none; width:210px; background:#fff; border:2px solid #1F2340; border-radius:16px; padding:12px 14px;
        box-shadow:0 4px 0 #1F2340;}
.ucard img {width:44px; height:44px; border-radius:12px; border:2px solid #1F2340; padding:5px; background:#fff;
            object-fit:contain; box-sizing:border-box;}
.ucard .un {font-weight:800; font-size:.92rem; line-height:1.2; margin-top:8px; min-height:2.3em;}
.ucard .uc {color:#5A6285; font-size:.8rem; margin-top:4px; font-weight:600;}
.sect {font-size:1.1rem; font-weight:800; margin:18px 0 0;}
.cname {font-size:1.15rem; font-weight:800;}
.cuni {color:#5A6285; font-size:.92rem;}
.score {margin-left:auto; text-align:right; min-width:100px;}
.score .v {font-size:1.6rem; font-weight:800; color:#6D4AFF;}
.score .t {font-size:.7rem; color:#5A6285; text-transform:uppercase; letter-spacing:.8px; font-weight:700;}
.bar {height:10px; border-radius:10px; background:#EEE9FF; margin:12px 0 10px; overflow:hidden; border:1.5px solid #1F2340;}
.bar i {display:block; height:100%; background:#6D4AFF;}
.meta {color:#5A6285; font-size:.84rem; display:flex; gap:16px; flex-wrap:wrap; font-weight:500;}
.mail {display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin-top:14px; padding:10px 12px;
       background:#D8F6E8; border:2px solid #1F2340; border-radius:12px;}
.mail code {background:transparent; color:#0B5D3B; font-size:1.02rem; font-weight:700;}
.mail .src {color:#2F6B53; font-size:.78rem; margin-left:auto;}
.nomail {margin-top:14px; padding:10px 12px; background:#FFF3C4; border:2px solid #1F2340; border-radius:12px;
         color:#5A4400; font-size:.88rem; font-weight:500;}
.links {display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;}
.lk {text-decoration:none !important; color:#1F2340 !important; border:2px solid #1F2340; background:#fff;
     border-radius:10px; padding:5px 12px; font-size:.82rem; font-weight:700;}
.lk:hover {background:#FFD84D;}
.lk.p {background:#6D4AFF; color:#fff !important;}
.lk.p:hover {background:#5B3AE6;}
.msg {border:2px solid #1F2340; border-radius:12px; padding:8px 12px; font-weight:600; font-size:.88rem; margin:2px 0 10px;}
.msg.bad {background:#FFD9D0;} .msg.warn {background:#FFF3C4;} .msg.good {background:#D8F6E8;} .msg.idle {background:#F3F0FF; font-weight:500;}
.badges {display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;}
.bd {border:2px solid #1F2340; border-radius:999px; padding:3px 11px; font-size:.78rem; font-weight:700; color:#1F2340 !important; text-decoration:none !important;}
.bd.rec {background:#D8F6E8;} .bd.norec {background:#FFD9D0;} .bd.info {background:#FFF3C4;} .bd.unk {background:#EEE9FF; font-weight:600;}
.bd.fund {background:#CFF3E6;} .bd.early {background:#E6DEFF;} .bd.mid {background:#FFF0B8;} .bd.senior {background:#E1E7F5;}
.why {margin-top:12px; padding:9px 12px; border:2px dashed #6D4AFF; border-radius:12px; background:#FAF8FF; font-size:.86rem; color:#2B3050;}
.why b {color:#6D4AFF;}
.bd.cyc {background:#E8F7EF; border-color:#1E1B3A;}
.pcard {background:#fff; border:2px solid #1E1B3A; border-radius:18px; box-shadow:5px 5px 0 #1E1B3A; padding:16px 18px; margin:14px 0;}
.pcard .ph1 {display:flex; align-items:center; gap:12px; flex-wrap:wrap;}
.pcard .pname {font-weight:800; font-size:1.08rem; color:#1E1B3A;}
.pcard .psub {color:#5B5F7A; font-size:.86rem;}
.pcard .pscore {margin-left:auto; text-align:right; font-weight:800; color:#6D4AFF; font-size:1.3rem;}
.pcard .pscore small {display:block; font-size:.68rem; color:#6B6B80; font-weight:600;}
.pcard .term {margin:10px 0 4px; padding:7px 12px; border-radius:10px; background:#F5F3FF; border:2px dashed #6D4AFF; font-size:.88rem;}
.pgrid {display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:8px; margin-top:8px;}
.pfact {background:#FFFDF8; border:2px solid #E4E1F2; border-radius:12px; padding:8px 11px; font-size:.86rem;}
.pfact .k {font-size:.68rem; letter-spacing:.06em; text-transform:uppercase; color:#6B6B80; font-weight:800;}
.pfact .na {color:#9A9AAE;}
.pfact a {color:#6D4AFF;}
.phero {position:relative; height:470px; border:2px solid #1F2340; border-radius:26px; overflow:hidden; margin:6px 0 22px;
        box-shadow:0 8px 0 #1F2340; background:#E9E6F7; display:flex; align-items:center; justify-content:center;}
.pslides {position:absolute; inset:0;}
.pslide {position:absolute; inset:0; background-size:cover; background-position:center; opacity:0;}
.ppanel {position:relative; z-index:2; max-width:780px; margin:0 20px; padding:18px 26px 16px; text-align:center;
         background:rgba(255,255,255,.8); 
         border:2px solid #1F2340; border-radius:22px; box-shadow:0 6px 0 #1F2340;}
.ppanel h1 {font-size:2.5rem; line-height:1.12; margin:0 0 10px; font-weight:800; letter-spacing:-.5px; color:#1F2340;}
.ppanel p {color:#3E4468; font-size:1.02rem; margin:0 auto; max-width:640px;}
.ppanel .steps {margin:16px 0 0;} .ppanel .step {font-size:.84rem; padding:7px 12px;}
.pcaps {position:fixed; right:14px; bottom:10px; z-index:50; width:70%; text-align:right; height:22px; pointer-events:none;}
.pcap a {pointer-events:auto;}
.pcap {position:absolute; right:0; bottom:0; opacity:0; font-size:.74rem; color:#fff; background:rgba(20,20,40,.62);
       padding:3px 10px; border-radius:999px; white-space:nowrap;}
.pcap a {color:#FFE08A !important; text-decoration:none;}
@media (max-width: 800px) {.phero{height:540px;} .ppanel h1{font-size:1.7rem;} .pcap{display:none;}}
#pm-bg {position:fixed; inset:0; z-index:0; pointer-events:none; background:#EEEAF8; overflow:hidden;}
#pm-bg .pm-layer {position:absolute; inset:0; background-size:cover; background-position:center; opacity:0;}
#pm-bg .pm-veil {position:absolute; inset:0; background:linear-gradient(rgba(255,253,248,.26), rgba(255,253,248,.08));}
#pm-cap {position:fixed; right:14px; bottom:10px; z-index:60;}
#pm-cap a {display:inline-block; background:rgba(20,20,40,.62); color:#fff !important; text-decoration:none !important;
           font-size:.78rem; padding:3px 11px; border-radius:999px;}
[data-testid="stMain"] {position:relative; z-index:1; background:transparent;}
.hero2 {margin:10px auto 22px;}
.slwrap {background:rgba(255,255,255,.82); border:2px solid #1F2340; border-radius:20px; padding:12px 8px 8px;}
.trust, .foot {background:rgba(255,255,255,.85); border-radius:14px; padding:8px 14px; width:fit-content; margin-left:auto; margin-right:auto;}
.slwrap {margin:6px 0 26px;}
.sltitle {text-align:center; font-weight:800; font-size:1.05rem; margin-bottom:10px; color:#1F2340;}
.slnote {text-align:center; font-size:.78rem; color:#6B6B80; margin-top:6px;}
.slider {overflow:hidden; -webkit-mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent); mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent);}
.sltrack {display:flex; gap:14px; width:max-content; padding:6px 4px 10px; animation:slide 60s linear infinite;}
.slider:hover .sltrack {animation-play-state:paused;}
@keyframes slide {from{transform:translateX(0);} to{transform:translateX(-50%);}}
.slcard {flex:0 0 auto; width:168px; background:#fff; border:2px solid #1F2340; border-radius:16px; box-shadow:0 4px 0 #1F2340;
         padding:12px; text-align:center;}
.slcard .slogo {width:44px; height:44px; border-radius:10px; border:1px solid #E4E1F2; background:#fff; padding:3px; object-fit:contain;}
.slcard .em {font-size:1.9rem; line-height:44px; height:44px;}
.slcard .tt {font-weight:800; font-size:.9rem; margin-top:6px;}
.slcard .ss {font-size:.76rem; color:#5B5F7A; margin-top:2px;}
.slcard.feat {width:190px;}
.labbox {margin-top:10px; padding:8px 12px; background:#F1F7FF; border:2px solid #1E1B3A; border-radius:12px; font-size:.86rem;}
.labbox .labt {font-weight:800; font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; color:#4B5BA6; margin-bottom:3px;}
.labbox .labrow {margin:2px 0;}
.labbox .labk {margin-left:8px; font-size:.74rem; color:#6B6B80; background:#fff; border:1px solid #D9DDF0; border-radius:999px; padding:1px 8px;}
.foot {color:#6B7399; font-size:.8rem; text-align:center; margin-top:40px;}
@media (max-width: 800px) {.tiles{grid-template-columns:repeat(2,1fr);} .hero h1{font-size:2.1rem;} .sticker{display:none;}}
</style>
"""

PALETTE = ["#C9B8FF", "#FFD84D", "#9FE3C8", "#FFB5A3", "#A9D4FF", "#FFC6E0", "#D5E8A0", "#FFD0A0"]


def msg(kind, text):
    """Coloured status line under an input. kind: bad | warn | good | idle."""
    st.markdown(f'<div class="msg {kind}">{html.escape(text)}</div>', unsafe_allow_html=True)


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


# ---------- one look per mode ----------

MODES = {
    "PhD": {
        "accent": "#6D4AFF", "hi": "#FFD84D", "bg": ("#FFE9A8", "#D9CCFF", "#CFF3E6"),
        "h1": 'Find the <span class="grad">right professor</span><br>for your PhD',
        "p": "Tell us what you work on. We scan recent research, rank professors whose work matches yours, "
             "and show who is recruiting, their lab and how to contact them.",
        "steps": ["Choose your field and start", "We match recent papers", "See recruiting, lab and email"],
        "stickers": ["📚", "✏️", "🎓", "🔬", "💡", "🌍"],
        "form": ("Find your PhD professors", "Describe your research area and we do the rest."),
        "button": "Find professors",
        "slider": ("What every professor card gives you", None),
    },
    "Internship": {
        "accent": "#E8590C", "hi": "#FFE08A", "bg": ("#FFD9B8", "#FFE9A8", "#FFF3D6"),
        "h1": 'Find a <span class="grad">lab</span><br>for your research internship',
        "p": "Short stay, real research. We find professors and labs working on your topic, "
             "so you can ask for an internship in the right place.",
        "steps": ["Choose your field and place", "We match labs and professors", "Reach out with the lab link"],
        "stickers": ["🧪", "🔭", "⚙️", "🧬", "🤖", "☀️"],
        "form": ("Find your internship lab", "Describe what you can work on and we find the labs."),
        "button": "Find labs and professors",
        "slider": ("Labs and institutes where students do research", "labs"),
    },
    "University programs": {
        "accent": "#0F8B8D", "hi": "#BDF0E3", "bg": ("#BFE9E1", "#CFE3FF", "#FFF3C4"),
        "h1": 'Find the <span class="grad">right university</span><br>for your PhD, worldwide',
        "p": "See which universities offer a PhD in your field, which subfields they are strong in, "
             "when they admit students and what they require.",
        "steps": ["Choose field, place and start term", "We list the universities", "See deadlines, GRE and documents"],
        "stickers": ["🏛️", "📝", "🗓️", "🎓", "🧭", "🗺️"],
        "form": ("Find universities", "Pick your field, place and start term. No description needed."),
        "button": "Find universities",
        "slider": ("Universities you can apply to", "unis"),
    },
}

WORLD_UNIS = [("MIT", "mit.edu", "USA"), ("Stanford", "stanford.edu", "USA"), ("Oxford", "ox.ac.uk", "UK"),
              ("Cambridge", "cam.ac.uk", "UK"), ("ETH Zurich", "ethz.ch", "Switzerland"), ("TUM", "tum.de", "Germany"),
              ("Columbia", "columbia.edu", "USA"), ("Carnegie Mellon", "cmu.edu", "USA"), ("UC Berkeley", "berkeley.edu", "USA"),
              ("Harvard", "harvard.edu", "USA"), ("Imperial College", "imperial.ac.uk", "UK"), ("UCL", "ucl.ac.uk", "UK"),
              ("EPFL", "epfl.ch", "Switzerland"), ("NUS", "nus.edu.sg", "Singapore"), ("NTU", "ntu.edu.sg", "Singapore"),
              ("Tsinghua", "tsinghua.edu.cn", "China"), ("Peking Univ.", "pku.edu.cn", "China"),
              ("Univ. of Tokyo", "u-tokyo.ac.jp", "Japan"), ("KAIST", "kaist.ac.kr", "South Korea"),
              ("Seoul National", "snu.ac.kr", "South Korea"), ("Toronto", "utoronto.ca", "Canada"), ("McGill", "mcgill.ca", "Canada"),
              ("Melbourne", "unimelb.edu.au", "Australia"), ("ANU", "anu.edu.au", "Australia"), ("IIT Bombay", "iitb.ac.in", "India"),
              ("IISc Bangalore", "iisc.ac.in", "India"), ("IIT Delhi", "iitd.ac.in", "India"), ("IIT Madras", "iitm.ac.in", "India"),
              ("TU Delft", "tudelft.nl", "Netherlands"), ("KTH", "kth.se", "Sweden"), ("Heidelberg", "uni-heidelberg.de", "Germany"),
              ("Sorbonne", "sorbonne-universite.fr", "France"), ("HKUST", "ust.hk", "Hong Kong"), ("Georgia Tech", "gatech.edu", "USA"),
              ("UT Austin", "utexas.edu", "USA"), ("Univ. of Washington", "washington.edu", "USA")]
LABS = [("MIT CSAIL", "mit.edu", "Computer science and AI"), ("Stanford AI Lab", "stanford.edu", "AI and robotics"),
        ("Berkeley AI Research", "berkeley.edu", "BAIR"), ("CMU Robotics Institute", "cmu.edu", "Robotics"),
        ("CMU Language Technologies", "cmu.edu", "NLP and speech"), ("Allen Institute for AI", "allenai.org", "Open research"),
        ("Mila", "mila.quebec", "Montreal, Canada"), ("Vector Institute", "vectorinstitute.ai", "Toronto, Canada"),
        ("ETH AI Center", "ethz.ch", "Zurich, Switzerland"), ("Max Planck Intelligent Systems", "mpg.de", "Germany"),
        ("UCL Centre for AI", "ucl.ac.uk", "London, UK"), ("Stanford HAI", "stanford.edu", "Human-centered AI")]
FEATURES = [("📧", "Email", "Public address from ORCID or their page"), ("🔬", "Lab", "The lab or group they lead"),
            ("🟢", "Recruiting", "Whether their page says they take students"), ("📅", "Your start term", "Pages that mention it"),
            ("💰", "Funding", "Active US NSF awards"), ("🎯", "Why it matches", "Shared topics and a paper to mention"),
            ("🖼️", "Photo and logo", "Know who you are writing to"), ("🔗", "Links", "Official page, LinkedIn, Scholar, DBLP")]


def mode_of(goal):
    return goal if goal in MODES else "PhD"


def mode_style(goal):
    m = MODES[mode_of(goal)]
    a, b, c = m["bg"]
    return f"""<style>
[data-testid="stAppViewContainer"] {{background:
  radial-gradient(circle at 8% 4%, {a} 0, transparent 30%), radial-gradient(circle at 95% 8%, {b} 0, transparent 30%),
  radial-gradient(circle at 80% 60%, {c} 0, transparent 28%), #FFFDF8;}}
.grad {{color:{m['accent']}; background:linear-gradient(transparent 62%, {m['hi']} 62%);}}
.step b {{background:{m['accent']};}}
.stButton>button[kind="primary"] {{background:{m['accent']};}}
.stButton>button[kind="primary"]:hover {{background:{m['accent']}; filter:brightness(.92);}}
.slcard .tt {{color:{m['accent']};}}
</style>"""


def hero_html(goal, photos=None):
    m = MODES[mode_of(goal)]
    steps = "".join(f'<div class="step"><b>{i + 1}</b>{t}</div>' for i, t in enumerate(m["steps"]))
    if photos and len(photos) >= 3:
        return f'<div class="ppanel hero2"><h1>{m["h1"]}</h1><p>{m["p"]}</p><div class="steps">{steps}</div></div>'
    st_ = "".join(f'<span class="sticker s{i + 1}">{s}</span>' for i, s in enumerate(m["stickers"]))
    return (f'<div class="hero">{st_}<h1>{m["h1"]}</h1><p>{m["p"]}</p><div class="steps">{steps}</div></div>')


def slider_html(goal):
    mode = mode_of(goal)
    title, kind = MODES[mode]["slider"]
    if kind == "unis":
        cards = [f'<div class="slcard"><img class="slogo" src="{e(logo_url(d))}" alt=""><div class="tt">{e(n)}</div>'
                 f'<div class="ss">{e(s)}</div></div>' for n, d, s in WORLD_UNIS]
        note = "Examples only, not a ranking. Your results come from the field and place you choose."
    elif kind == "labs":
        cards = [f'<div class="slcard"><img class="slogo" src="{e(logo_url(d))}" alt=""><div class="tt">{e(n)}</div>'
                 f'<div class="ss">{e(s)}</div></div>' for n, d, s in LABS]
        note = "Examples of well-known labs. Your results come from your own research topic."
    else:
        cards = [f'<div class="slcard feat"><div class="em">{em}</div><div class="tt">{e(t)}</div>'
                 f'<div class="ss">{e(s)}</div></div>' for em, t, s in FEATURES]
        note = ""
    track = "".join(cards) * 2
    return (f'<div class="slwrap"><div class="sltitle">{e(title)}</div><div class="slider"><div class="sltrack">{track}</div></div>'
            + (f'<div class="slnote">{e(note)}</div>' if note else "") + "</div>")



BG_JS = """
<script>
(function(){
  var P = window.parent, D = P.document, data = __DATA__, id = Math.random().toString(36).slice(2);
  function shuffle(a){ for (var i=a.length-1;i>0;i--){ var j=Math.floor(Math.random()*(i+1)); var t=a[i]; a[i]=a[j]; a[j]=t; } return a; }
  var host = D.querySelector('[data-testid="stAppViewContainer"]') || D.body;
  var S = P.__pmBg;
  var bg = D.getElementById("pm-bg"), cap = D.getElementById("pm-cap");
  if (!S || S.mode !== data.mode || !bg) {
    if (bg) bg.remove(); if (cap) cap.remove();
    S = P.__pmBg = {mode: data.mode, order: shuffle(data.items.slice()), i: -1, cur: 0};
    bg = D.createElement("div"); bg.id = "pm-bg";
    bg.innerHTML = '<div class="pm-layer"></div><div class="pm-layer"></div><div class="pm-veil"></div>';
    cap = D.createElement("div"); cap.id = "pm-cap";
    host.appendChild(bg); host.appendChild(cap);
  }
  S.owner = id;
  var layers = bg.querySelectorAll(".pm-layer");
  function show(){
    S.i += 1;
    if (S.i >= S.order.length) { S.order = shuffle(S.order); S.i = 0; }
    var it = S.order[S.i], nxt = S.cur ^ 1, img = new P.Image();
    img.onload = function(){
      layers[nxt].style.backgroundImage = 'url("' + it.url + '")';
      layers[nxt].style.transition = "none"; layers[nxt].style.transform = "scale(1)";
      void layers[nxt].offsetWidth;
      layers[nxt].style.transition = "opacity 1.2s ease";
      layers[nxt].style.opacity = 1;
      layers[S.cur].style.opacity = 0; S.cur = nxt;
      cap.innerHTML = "";
      var a = D.createElement("a"); a.href = it.page || "#"; a.target = "_blank"; a.rel = "noopener";
      a.title = (it.credit ? "Photo: " + it.credit : "Photo") + (it.license ? " (" + it.license + ")" : "") + ", Wikimedia Commons";
      a.textContent = "📍 " + it.label; cap.appendChild(a);
    };
    img.onerror = function(){ if (S.owner === id) setTimeout(show, 200); };
    img.src = it.url;
  }
  if (S.i < 0) show();
  var t = setInterval(function(){ if (S.owner !== id) { clearInterval(t); return; } show(); }, data.interval || 7000);
})();
</script>
"""

CLEAR_JS = """<script>(function(){var P=window.parent,D=P.document;
["pm-bg","pm-cap"].forEach(function(i){var e=D.getElementById(i); if(e) e.remove();}); P.__pmBg=null;})();</script>"""


def bg_script(photos, mode, interval=7000):
    """JavaScript for components.html: a full-page background that slides through many photos in random order."""
    import json as _json
    items = [{k: p.get(k, "") for k in ("url", "label", "page", "credit", "license")} for p in photos]
    data = _json.dumps({"mode": mode, "items": items, "interval": interval}).replace("</", "<\\/")
    return BG_JS.replace("__DATA__", data)


def nav(right="Free research tool"):
    st.markdown(
        f'<div class="nav"><div class="brand"><div class="logo">🎓</div>Gradvia</div>'
        f'<div class="pill">{html.escape(right)}</div></div>', unsafe_allow_html=True)


def initials(name):
    parts = [p for p in name.replace(".", " ").split() if p]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def color_for(name):
    return PALETTE[sum(map(ord, name)) % len(PALETTE)]


def e(x):
    return html.escape(str(x), quote=True)


def logo_url(domain):
    return f"https://www.google.com/s2/favicons?domain={quote(domain)}&sz=128" if domain else ""


def logo_img(domain, cls="ulogo"):
    u = logo_url(domain)
    return f'<img class="{cls}" src="{e(u)}" alt="">' if u else ""


def university_strip(unis, domains, limit=12):
    """Row of university cards: logo, name, professor count."""
    out = []
    for u in unis[:limit]:
        n = u["professors"]
        out.append(f'<div class="ucard">{logo_img(domains.get(u["university"], ""), "")}'
                   f'<div class="un">{e(u["university"])}</div>'
                   f'<div class="uc">{n} professor{"" if n == 1 else "s"}</div></div>')
    return f'<div class="unis">{"".join(out)}</div>'


REC_LABEL = {"recruiting": ("🟢 Recruiting students", "rec"), "not_recruiting": ("🔴 Not recruiting", "norec"),
             "info": ("🟡 Has applicant info", "info"), "unknown": ("⚪ Taking students? Unknown", "unk")}


def badges_html(r, contact):
    out = []
    rec = contact.get("recruiting") or {"status": "unknown"}
    label, cls = REC_LABEL.get(rec.get("status"), REC_LABEL["unknown"])
    tip = (rec.get("snippet") or "No statement found on the pages checked.")[:220]
    src = rec.get("source", "")
    out.append(f'<a class="bd {cls}" title="{e(tip)}" ' + (f'href="{e(src)}" target="_blank"' if src else "") + f'>{label}</a>')
    cyc = contact.get("cycle")
    if cyc:
        out.append(f'<span class="bd cyc" title="{e(cyc)}">📅 Page mentions your start term</span>')
    it = contact.get("intern")
    if it:
        out.append(f'<a class="bd cyc" href="{e(it["url"])}" target="_blank" title="{e(it["text"])}">🎓 Page mentions interns or summer students</a>')
    f = contact.get("funding")
    if f:
        ends = f.get("ends", "")
        out.append(f'<a class="bd fund" href="{e(f["url"])}" target="_blank" title="{e(f.get("title", ""))}">'
                   f'💰 NSF funded: {f["count"]} active · ${f["total"]:,}' + (f' · ends {e(ends)}' if ends else "") + "</a>")
    c = contact.get("career")
    if c:
        cls2 = {"Early-career": "early", "Mid-career": "mid", "Senior": "senior"}[c["label"]]
        out.append(f'<span class="bd {cls2}" title="Years since first indexed paper ({c["first_year"]})">'
                   f'🎓 {e(c["label"])} · ~{c["years"]} yrs publishing</span>')
    return '<div class="badges">' + "".join(out) + "</div>"


def why_html(r):
    terms = r.get("why") or []
    tp = (r.get("top_papers") or [{}])[0]
    if not terms and not tp.get("title"):
        return ""
    bits = []
    if terms:
        bits.append("Shared topics with your work: " + ", ".join(f"<b>{e(t)}</b>" for t in terms))
    if tp.get("title"):
        title = e(tp["title"][:110])
        bits.append(f'Mention their {e(tp.get("year", ""))} paper: <a href="{e(tp.get("url", ""))}" target="_blank">{title}</a>')
    return '<div class="why">' + "<br>".join(bits) + "</div>"


def lab_list(r, contact):
    """All labs known for this professor: [{name, url, kind}]. Page lab first, then labs named on their papers."""
    out, seen = [], set()
    pl = (contact or {}).get("lab")
    if pl:
        out.append({"name": pl["name"], "url": pl.get("url", ""), "kind": pl.get("kind", "")})
        seen.add(pl["name"].lower())
    for lb in r.get("labs") or []:
        n = lb["name"]
        if any(n.lower() in s or s in n.lower() for s in seen):
            continue
        out.append({"name": n, "url": "", "kind": f"Named on {lb['papers']} of their papers"})
        seen.add(n.lower())
    return out[:3]


def lab_html(r, contact):
    labs = lab_list(r, contact)
    orgs = r.get("other_orgs") or []
    if not labs and not orgs:
        return ""
    rows = []
    for lb in labs:
        nm = e(lb["name"])
        nm = f'<a href="{e(lb["url"])}" target="_blank">{nm}</a>' if lb["url"] else f"<b>{nm}</b>"
        rows.append(f'<div class="labrow">🔬 {nm}<span class="labk">{e(lb["kind"])}</span></div>')
    if orgs:
        rows.append('<div class="labrow">🏢 Also affiliated with: ' + ", ".join(f"<b>{e(o)}</b>" for o in orgs) +
                    '<span class="labk">company, institute or non-university lab</span></div>')
    return '<div class="labbox"><div class="labt">Lab / group</div>' + "".join(rows) + "</div>"


def _fact(k, v, src="", tip=""):
    if v:
        body = e(v) + (f' <a href="{e(src)}" target="_blank" title="source">↗</a>' if src else "")
    else:
        body = '<span class="na">Not found on the pages checked</span>'
    return f'<div class="pfact" title="{e(tip)}"><div class="k">{e(k)}</div>{body}</div>'


def _entry(info, qual):
    import programs
    return programs.entry_for(info, qual)


def program_card(uni, domain, info, links, profs, term_icon, term_msg, browse=False, qual=""):
    """One university: research match, intake terms, deadlines, tests, documents, how admission works."""
    if browse:
        chips = "".join(f'<span class="bd unk">{e(s["name"])} · {s["count"]:,}</span>' for s in uni.get("subfields", [])[:4])
        where = ", ".join(x for x in (uni.get("city"), uni.get("region")) if x)
        extra = []
        if uni.get("rank"):
            extra.append(f'research output rank #{uni["rank"]}')
        if uni.get("h_index"):
            extra.append(f'h-index {uni["h_index"]:,}')
        if uni.get("all_works"):
            extra.append(f'{uni["all_works"]:,} papers in total')
        head = (f'<div class="ph1">{logo_img(domain)}<div><div class="pname">{e(uni["university"])}</div>'
                f'<div class="psub">{e(" · ".join(x for x in [where] + extra if x))}</div></div>'
                f'<div class="pscore">{uni["papers"]:,}<small>recent papers in this field</small></div></div>'
                + (f'<div class="badges" style="margin-top:8px"><span class="psub" style="margin-right:4px">Most active in:</span>{chips}</div>' if chips else ""))
    else:
        score = int(round(uni["research_match"]))
        top = ", ".join(e(p["name"]) for p in profs[:3])
        head = (f'<div class="ph1">{logo_img(domain)}<div><div class="pname">{e(uni["university"])}</div>'
                f'<div class="psub">{uni["professors"]} professor{"" if uni["professors"] == 1 else "s"} work close to your topic'
                + (f': {top}' if top else "") + f'</div></div>'
                f'<div class="pscore">{score}%<small>research match</small></div></div>')
    term = f'<div class="term">{term_icon} {e(term_msg)}</div>' if term_msg else ""
    status = info.get("status")
    if status == "found":
        src = info.get("sources", {})
        dl = info.get("deadlines") or []
        dl_txt = "; ".join(d["date"] for d in dl)
        dl_src = dl[0]["url"] if dl else ""
        tests = " · ".join(x for x in (info.get("toefl"), info.get("ielts")) if x)
        gre = info.get("gre", "")
        gre_txt = gre
        _et, _eu, _en = _entry(info, qual)
        grid = "".join(([_fact("Entry for your qualification", _et or "Not stated on the pages read", _eu, _en)] if qual else []) + [
            _fact("Intake terms", ", ".join(info.get("terms") or []) + (" (Fall only)" if info.get("fall_only") else ""),
                  info.get("url", "")),
            _fact("Deadlines mentioned", dl_txt, dl_src, dl[0]["context"] if dl else ""),
            _fact("GRE", gre_txt, src.get("gre", ""), info.get("gre_note", "")),
            _fact("English test", tests, src.get("toefl") or src.get("ielts", "")),
            _fact("Minimum GPA", info.get("gpa", ""), src.get("gpa", "")),
            _fact("Application fee", info.get("fee", ""), src.get("fee", "")),
            _fact("Documents", ", ".join(info.get("documents") or [])),
            _fact("How admission works", " · ".join(info.get("style") or [])),
            _fact("Areas named on program pages", ", ".join(info.get("areas") or [])),
        ])
        body = f'<div class="pgrid">{grid}</div>'
        title = info.get("title") or "Program page"
        body += (f'<div class="psub" style="margin-top:8px">Read from: <a href="{e(info["url"])}" target="_blank">{e(title[:90])}</a>. '
                 'Read live ' + e(info.get("checked", "")) + (f'; page last modified {e(info["modified"])}' if info.get("modified") else "") +
                 '. Pages change, so confirm on the official page before you apply.</div>')
    elif status == "no_key":
        body = '<div class="nomail">This university\'s admission pages were not read in this search (no search key, or today\'s free limit is used). Use the links below.</div>'
    elif status == "search_error":
        body = '<div class="nomail">Could not look this up right now. Use the links below.</div>'
    else:
        body = '<div class="nomail">No program details found on the pages checked. Use the links below.</div>'
    lk = "".join(f'<a class="lk{" p" if i == 0 else ""}" href="{e(l["url"])}" target="_blank">{e(l["label"])}</a>'
                 for i, l in enumerate(links))
    return f'<div class="pcard">{head}{term}{body}<div class="links" style="margin-top:10px">{lk}</div></div>'


def internship_card(p):
    """One internship program: application window, eligibility, period, stipend, how to apply."""
    flag = {"IN": "🇮🇳", "US": "🇺🇸", "DE": "🇩🇪", "CA": "🇨🇦", "CH": "🇨🇭", "GB": "🇬🇧", "SG": "🇸🇬", "JP": "🇯🇵"}.get(p.get("country", ""), "🌍")
    head = (f'<div class="ph1"><span class="ph" style="display:flex;align-items:center;justify-content:center;font-size:1.4rem">{flag}</span>'
            f'<div><div class="pname">{e(p["name"][:110])}</div>'
            f'<div class="psub">{e(p.get("year_note", ""))}</div></div></div>')
    if p.get("status") == "found":
        w = p.get("window") or []
        w_txt = "; ".join(x["date"] for x in w)
        el = p.get("eligibility") or []
        grid = "".join([
            _fact("Dates mentioned near 'apply' or 'deadline'", w_txt, p["url"], w[0]["context"] if w else ""),
            _fact("Eligibility", " ".join(el[:2]), p["url"], " | ".join(el)),
            _fact("Period", p.get("period", ""), p["url"]),
            _fact("Stipend or support", p.get("stipend", ""), p["url"]),
            _fact("How to apply", p.get("how", ""), p["url"]),
        ])
        body = (f'<div class="pgrid">{grid}</div><div class="psub" style="margin-top:8px">Read from: '
                f'<a href="{e(p["url"])}" target="_blank">{e((p.get("title") or p["name"])[:90])}</a>. Read live {e(p.get("checked", ""))}'
                + (f'; page last modified {e(p["modified"])}' if p.get("modified") else "")
                + '. Dates change every year, so confirm on the official page.</div>')
    elif p.get("status") == "no_key":
        body = '<div class="nomail">This program page was not read in this search (no search key, or today\'s free limit is used). Use the link below.</div>'
    elif p.get("status") == "search_error":
        body = '<div class="nomail">Could not look this up right now. Use the link below.</div>'
    else:
        body = '<div class="nomail">No dates or eligibility found on the pages checked. Use the link below.</div>'
    lk = "".join(f'<a class="lk{" p" if i == 0 else ""}" href="{e(l["url"])}" target="_blank">{e(l["label"])}</a>'
                 for i, l in enumerate(p.get("links") or []))
    if p.get("status") == "found" and not lk:
        lk = f'<a class="lk p" href="{e(p["url"])}" target="_blank">Open official page</a>'
    return f'<div class="pcard">{head}{body}<div class="links" style="margin-top:10px">{lk}</div></div>'


def professor_card(r, contact, links):
    """HTML for one professor card. `contact` is the enrich_contacts result for this person."""
    score = int(round(r["fit_score"]))
    ph = contact.get("photo", "")
    photo_html = (f'<span class="ph" style="background-image:url(&quot;{e(ph)}&quot;)"></span>'
                  if ph.startswith("http") else "")
    if contact.get("email"):
        sub = quote(f"Prospective student: {r['name']}")
        mail = (f'<div class="mail">📧 <code>{e(contact["email"])}</code>'
                f'<a class="lk p" href="mailto:{e(contact["email"])}?subject={sub}">Write email</a>'
                f'<span class="src">{e(contact.get("detail", ""))} · '
                f'<a class="lk" style="padding:2px 8px" href="{e(contact["source"])}" target="_blank">source</a></span></div>')
    else:
        why = {"no_key": "No public email on record. Use the links below to reach them.",
               "not_found": "No email published on the pages checked. Use the links below; some pages use a contact form.",
               "search_error": "Could not look this up right now. Use the links below."}.get(
            contact.get("status"), "Use the links below to reach them.")
        mail = f'<div class="nomail">✉️ {e(why)}</div>'
    extra = "".join(f'<a class="lk" href="{e(u["url"])}" target="_blank">{e(u["label"][:24])}</a>'
                    for u in contact.get("urls", [])[:2])
    lk = "".join(f'<a class="lk{" p" if i == 0 else ""}" href="{e(l["url"])}" target="_blank">{e(l["label"])}</a>'
                 for i, l in enumerate(links))
    return f"""
<div class="card">
  <div class="ctop">
    <div class="avatar" style="background:{color_for(r['name'])}">{e(initials(r['name']))}{photo_html}</div>
    <div><div class="cname">{e(r['name'])}</div><div class="cuni">{logo_img(r.get('inst_domain', ''))}<span>{e(r['institution'])}</span></div></div>
    <div class="score"><div class="v">{score}%</div><div class="t">research match</div></div>
  </div>
  <div class="bar"><i style="width:{max(4, min(score, 100))}%"></i></div>
  <div class="meta"><span>h-index {r['h_index']}</span><span>{r['n_papers']} matching papers</span>
    <span>latest paper {r['latest_year']}</span></div>
  {badges_html(r, contact)}
  {why_html(r)}
  {lab_html(r, contact)}
  {mail}
  <div class="links">{lk}{extra}</div>
</div>"""
