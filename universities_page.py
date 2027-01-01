"""Page 3: universities offering PhD programs (no research description needed)."""
from datetime import date

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import finder_core as core
import i18n
import limiter
import programs
import ui

ui.inject()
components.html(ui.CLEAR_JS, height=0)
state = st.session_state.get("uni_result")
if not state:
    st.switch_page("search_page.py")
st.markdown(ui.mode_style("University programs"), unsafe_allow_html=True)
t = i18n.t

# ---- edit in place: change start term, course level or qualification without a new search ----
_sid = state.get("pulled", "")
_LEVEL_NAMES = {"phd": "PhD (doctorate)", "master": "Master's", "bachelor": "Bachelor's", "diploma": "Diploma or certificate"}
_QUALS = {"": "Not selected", "bachelor": "Bachelor's", "master": "Master's"}
_cur_start, _cur_level, _cur_qual = state.get("start", ""), state.get("level", "phd"), state.get("qual", "")
with st.expander("✏️ " + t("Edit without starting over")):
    _terms = core.start_terms()
    _opts = _terms if _cur_start in _terms or not _cur_start else [_cur_start] + _terms
    e1, e2, e3 = st.columns(3)
    new_start = e1.selectbox(t("Start term"), _opts, index=_opts.index(_cur_start) if _cur_start in _opts else 0,
                             key=f"ed_start_{_sid}")
    new_level = e2.selectbox(t("Course level"), list(programs.LEVELS), index=list(programs.LEVELS).index(_cur_level),
                             format_func=lambda k: t(_LEVEL_NAMES[k]), key=f"ed_level_{_sid}")
    if new_level == "phd":
        new_qual = e3.selectbox(t("Your qualification"), list(_QUALS), index=list(_QUALS).index(_cur_qual),
                                format_func=lambda k: t(_QUALS[k]), key=f"ed_qual_{_sid}")
    else:
        new_qual = ""
    st.caption("A new start term or qualification updates the page at once. A new course level reads the admission pages again.")
_changed = False
if new_start != _cur_start:
    state["start"] = new_start
    state["summary"]["Start"] = new_start
    _changed = True
if new_qual != _cur_qual:
    state["qual"] = new_qual
    _changed = True
if new_level != _cur_level:
    state["level"] = new_level
    state["summary"]["Course"] = programs.level_words(new_level)[0]
    st.session_state.pop("uni_programs", None)
    _changed = True
if _changed:
    # keep the search form in step, so "Edit search" shows what is on this page now
    st.session_state["f_start"] = state.get("start", "")
    st.session_state["f_level"] = state.get("level", "phd")
    st.session_state["f_qual"] = {"bachelor": "Bachelor's (BTech, BSc, BCA, BE...)",
                                  "master": "Master's (MTech, MSc, MCA, MS...)"}.get(state.get("qual", ""), "Not selected")
    st.rerun()
level = state.get("level", "phd")

unis, start, field_name = state["unis"], state.get("start", ""), state["summary"].get("Field", "")
brave_key = core.get_brave_key()

ui.nav("Programs")
tl, trf, tr = st.columns([5, 1.3, 1])
with tl:
    chips = "".join(f'<span class="chip">{ui.e(k)}: <b>{ui.e(v)}</b></span>' for k, v in state["summary"].items())
    st.markdown(f'<div class="rhead"><h1>{programs.level_words(level)[0]} programs</h1></div><div class="chips">{chips}</div>', unsafe_allow_html=True)
if trf.button(t("🔄 Refresh live data"), width="stretch", help="Run the search again right now with the newest data."):
    import time as _t
    with st.spinner("Pulling the newest data..."):
        ur_ = core.browse_universities(*state["args"])
        state["unis"], state["notes"], state["pulled"] = ur_["unis"], ur_["notes"], _t.strftime("%d %b %Y, %H:%M")
    st.session_state.pop("uni_programs", None)
    st.rerun()
if tr.button(t("✏️ Edit search"), width="stretch", help="Go back to the form. Your answers are still there."):
    st.switch_page("search_page.py")
st.caption(f"🕒 Data pulled live from OpenAlex and each university's own pages at {state.get('pulled', 'search time')}. "
           "Press Refresh to get the newest.")
for n in state["notes"]:
    st.caption(f"ℹ️ {n}")
limiter.own_key_box()
if not unis:
    st.warning("No universities found. Try a wider place, another subfield, or search worldwide.")
    st.stop()

if "uni_programs" not in st.session_state:
    key_ = limiter.allow(len(unis))
    if key_:
        bar = st.progress(0.0, text="Reading admission pages...")
        st.session_state["uni_programs"] = programs.enrich_programs(
            [{"university": u["university"], "domain": u["domain"]} for u in unis], core.field_query(field_name), key_, start,
            on_progress=lambda i, n: bar.progress(i / n, text=f"Admission pages: {i} of {n}"), level=level)
        bar.empty()
    else:
        st.session_state["uni_programs"] = {}
progs = st.session_state["uni_programs"]
n_pages = sum(1 for i in progs.values() if i.get("status") == "found")
n_term = sum(1 for u in unis if programs.term_check(progs.get(u["university"]) or {}, start)[0] == "\u2705")

st.markdown(f"""
<div class="tiles">
  <div class="tile"><div class="n">{len(unis)}</div><div class="l">Universities found</div></div>
  <div class="tile"><div class="n">{n_pages}</div><div class="l">With program details read</div></div>
  <div class="tile"><div class="n">{n_term}</div><div class="l">Listing a {ui.e(start.split(' ')[0]) if start else 'your'} intake</div></div>
  <div class="tile"><div class="n">{len({s['name'] for u in unis for s in u['subfields']})}</div><div class="l">Subfields covered</div></div>
</div>""", unsafe_allow_html=True)

tab_list, tab_rank, tab_table, tab_info = st.tabs([t("Universities"), t("Research ranking"), t("Compare table"), t("About")])
with tab_list:
    all_subs = sorted({s["name"] for u in unis for s in u["subfields"]})
    qual = state.get("qual", "")
    f1, f2, f3 = st.columns([2, 1, 1])
    pick = f1.selectbox("Subfield", ["All subfields"] + all_subs)
    only_term = f2.toggle(t("Only with my start term"), value=False)
    only_nogre = f3.toggle("Only where GRE is not required", value=False)
    hide_master = st.toggle("Hide programs that require a master's first", value=False) if qual == "bachelor" else False
    shown = 0
    for u in unis:
        info = progs.get(u["university"]) or {"status": "no_key"}
        icon, msg = programs.term_check(info, start)
        if pick != "All subfields" and pick not in [s["name"] for s in u["subfields"]]:
            continue
        if only_term and icon != "\u2705":
            continue
        if only_nogre and info.get("gre") not in ("Not required", "Not accepted", "Optional"):
            continue
        if hide_master and ((info.get("entry") or {}).get("master") or {}).get("status") == "required":
            continue
        st.markdown(ui.program_card(u, u["domain"], info, programs.program_links(u["university"], core.field_query(field_name), u["domain"], level)
                                    + [dict(l, label="Rank: " + l["label"]) for l in core.ranking_links(u["university"], core.field_query(field_name))],
                                    [], icon, msg, browse=True, qual=qual), unsafe_allow_html=True)
        shown += 1
    if not shown:
        st.info("No university matches these filters. Turn one off to see more.")
    if not brave_key:
        st.caption("Tip: deadlines, GRE and other requirements fill in automatically once a search key is added to the app. "
                   "Until then each card has search links.")

with tab_rank:
    st.markdown("**Gradvia research output ranking.** Universities in your field and place, ordered by how many papers they "
                f"published since {state['args'][5]}, from the open OpenAlex database. This is not an official ranking.")
    rk = pd.DataFrame([{"Rank": u.get("rank", i + 1), "University": u["university"], "Papers in this field": u["papers"],
                        "h-index (all fields)": u.get("h_index", 0),
                        "Citations per paper, last 2 years": round(u.get("citedness", 0) or 0, 2)} for i, u in enumerate(unis)])
    st.dataframe(rk, hide_index=True, width="stretch")
    st.bar_chart(rk.head(15).set_index("University")["Papers in this field"], horizontal=True)
    st.markdown("**Official rankings** (open each on its own website; Gradvia does not copy their tables):")
    st.markdown(" · ".join(f"[{n}]({u})" for n, u in [
        ("QS World University Rankings", "https://www.topuniversities.com/university-rankings"),
        ("Times Higher Education", "https://www.timeshighereducation.com/world-university-rankings"),
        ("US News Best Global Universities", "https://www.usnews.com/education/best-global-universities"),
        ("ShanghaiRanking (ARWU)", "https://www.shanghairanking.com/rankings/arwu"),
        ("CSRankings (computer science)", "https://csrankings.org")]))
    st.caption("Each university card also has a link per official ranking, searched for that university and your field.")

with tab_table:
    rows = []
    for u in unis:
        i = progs.get(u["university"]) or {}
        rows.append({"Research rank": u.get("rank", ""), "University": u["university"], "City": u["city"], "State / region": u["region"],
                     "Recent papers": u["papers"], "h-index": u.get("h_index", ""), "Active subfields": ", ".join(f"{s['name']} ({s['count']})" for s in u["subfields"]),
                     "Start term check": programs.term_check(i, start)[1], "Intake terms": ", ".join(i.get("terms") or []),
                     "Deadlines mentioned": "; ".join(d["date"] for d in i.get("deadlines") or []), "GRE": i.get("gre", ""),
                     "English test": " / ".join(t for t in (i.get("toefl"), i.get("ielts")) if t),
                     "Entry for your qualification": programs.entry_for(i, state.get("qual", ""))[0],
                     "Minimum GPA": i.get("gpa", ""), "Application fee": i.get("fee", ""),
                     "Documents": ", ".join(i.get("documents") or []), "How admission works": " | ".join(i.get("style") or []),
                     "Areas named on program pages": ", ".join(i.get("areas") or []), "Program page": i.get("url", ""),
                     "Data pulled on": date.today().isoformat()})
    df = pd.DataFrame(rows)
    st.dataframe(df, hide_index=True, width="stretch")
    st.download_button(t("Download as CSV"), df.to_csv(index=False).encode("utf-8-sig"), "university_programs.csv", "text/csv")

with tab_info:
    st.markdown("""
**What this list is:** universities ranked by how many papers they published recently in your field, place and subfield.
"Most active in" shows the subfields where each one publishes most. Strong research output usually means strong programs,
but it is not an official list of courses. Course level (PhD, master's, bachelor's, diploma) decides which pages are read.

**Where requirements come from:** the app searches for each university's admission pages for the course level you chose and reads them: intake
terms, deadlines, GRE, TOEFL/IELTS, GPA, fee, documents and how admission works. Pages change every year and wording
varies, so a fact can be missing or wrong. Every fact links to the page it came from. Confirm on the official page.
""")
