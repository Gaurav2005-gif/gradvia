"""Page 3: universities offering PhD programs (no research description needed)."""
from datetime import date

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import finder_core as core
import programs
import ui

ui.inject()
components.html(ui.CLEAR_JS, height=0)
state = st.session_state.get("uni_result")
if not state:
    st.switch_page("search_page.py")
st.markdown(ui.mode_style("University programs"), unsafe_allow_html=True)

unis, start, field_name = state["unis"], state.get("start", ""), state["summary"].get("Field", "")
brave_key = core.get_brave_key()

ui.nav("Programs")
tl, trf, tr = st.columns([5, 1.3, 1])
with tl:
    chips = "".join(f'<span class="chip">{ui.e(k)}: <b>{ui.e(v)}</b></span>' for k, v in state["summary"].items())
    st.markdown(f'<div class="rhead"><h1>PhD programs</h1></div><div class="chips">{chips}</div>', unsafe_allow_html=True)
if trf.button("🔄 Refresh live data", width="stretch", help="Run the search again right now with the newest data."):
    import time as _t
    with st.spinner("Pulling the newest data..."):
        ur_ = core.browse_universities(*state["args"])
        state["unis"], state["notes"], state["pulled"] = ur_["unis"], ur_["notes"], _t.strftime("%d %b %Y, %H:%M")
    st.session_state.pop("uni_programs", None)
    st.rerun()
if tr.button("← New search", width="stretch"):
    st.switch_page("search_page.py")
st.caption(f"🕒 Data pulled live from OpenAlex and each university's own pages at {state.get('pulled', 'search time')}. "
           "Press Refresh to get the newest.")
for n in state["notes"]:
    st.caption(f"ℹ️ {n}")
if not unis:
    st.warning("No universities found. Try a wider place, another subfield, or search worldwide.")
    st.stop()

if "uni_programs" not in st.session_state:
    if brave_key:
        bar = st.progress(0.0, text="Reading admission pages...")
        st.session_state["uni_programs"] = programs.enrich_programs(
            [{"university": u["university"], "domain": u["domain"]} for u in unis], field_name, brave_key, start,
            on_progress=lambda i, n: bar.progress(i / n, text=f"Admission pages: {i} of {n}"))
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

tab_list, tab_table, tab_info = st.tabs(["Universities", "Compare table", "About"])
with tab_list:
    all_subs = sorted({s["name"] for u in unis for s in u["subfields"]})
    qual = state.get("qual", "")
    f1, f2, f3 = st.columns([2, 1, 1])
    pick = f1.selectbox("Subfield", ["All subfields"] + all_subs)
    only_term = f2.toggle("Only with my start term", value=False)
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
        st.markdown(ui.program_card(u, u["domain"], info, programs.program_links(u["university"], field_name, u["domain"]),
                                    [], icon, msg, browse=True, qual=qual), unsafe_allow_html=True)
        shown += 1
    if not shown:
        st.info("No university matches these filters. Turn one off to see more.")
    if not brave_key:
        st.caption("Tip: deadlines, GRE and other requirements fill in automatically once a search key is added to the app. "
                   "Until then each card has search links.")

with tab_table:
    rows = []
    for u in unis:
        i = progs.get(u["university"]) or {}
        rows.append({"University": u["university"], "City": u["city"], "State / region": u["region"],
                     "Recent papers": u["papers"], "Active subfields": ", ".join(f"{s['name']} ({s['count']})" for s in u["subfields"]),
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
    st.download_button("Download as CSV", df.to_csv(index=False).encode("utf-8-sig"), "phd_programs.csv", "text/csv")

with tab_info:
    st.markdown("""
**What this list is:** universities ranked by how many papers they published recently in your field, place and subfield.
"Most active in" shows the subfields where each one publishes most. Strong research output usually means a strong PhD
program, but it is not an official list of PhD tracks.

**Where requirements come from:** the app searches for each university's PhD admission pages and reads them: intake
terms, deadlines, GRE, TOEFL/IELTS, GPA, fee, documents and how admission works. Pages change every year and wording
varies, so a fact can be missing or wrong. Every fact links to the page it came from. Confirm on the official page.
""")
