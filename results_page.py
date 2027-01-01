"""Page 2: results."""
import io
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import finder_core as core
import i18n
import internships
import limiter
import programs
import ui

ui.inject()
components.html(ui.CLEAR_JS, height=0)

state = st.session_state.get("result")
if not state:
    st.switch_page("search_page.py")

res, rows = state["res"], state["res"]["rows"]
brave_key = core.get_brave_key()
goal, start = state.get("goal", "PhD"), state.get("start", "")
uni_mode = goal == "University programs"

t = i18n.t
if goal != "Internship":
    _terms = core.start_terms()
    _opts = _terms if start in _terms or not start else [start] + _terms
    with st.expander("✏️ " + t("Edit without starting over")):
        _new_start = st.selectbox(t("Start term"), _opts, index=_opts.index(start) if start in _opts else 0,
                                  key=f"ed_start_{state.get('pulled', '')}")
        st.caption("A new start term re-checks each professor's page for it. To change field, place or topic use Edit search; "
                   "your answers stay in the form.")
    if _new_start != start:
        state["start"] = _new_start
        state["summary"]["Start"] = _new_start
        st.session_state.pop("contacts", None)
        st.session_state["f_start"] = _new_start
        st.rerun()

ui.nav("Results")
top_l, top_rf, top_r = st.columns([5, 1.3, 1])
with top_l:
    chips = "".join(f'<span class="chip">{ui.e(k)}: <b>{ui.e(v)}</b></span>' for k, v in state["summary"].items())
    st.markdown(f'<div class="rhead"><h1>{t("Your matches")}</h1></div><div class="chips">{chips}</div>',
                unsafe_allow_html=True)
if top_rf.button(t("🔄 Refresh live data"), width="stretch", help="Run the search again right now with the newest data."):
    import time as _t
    with st.spinner("Pulling the newest data..."):
        interest_, kw_ = state["args"]
        state["res"] = core.search(interest_, **kw_)
        state["pulled"] = _t.strftime("%d %b %Y, %H:%M")
    for k_ in ("contacts", "programs", "int_programs"):
        st.session_state.pop(k_, None)
    st.rerun()
if top_r.button(t("✏️ Edit search"), width="stretch", help="Go back to the form. Your answers are still there."):
    st.switch_page("search_page.py")

st.caption(f"🕒 Data pulled live from OpenAlex, ORCID and official university pages at {state.get('pulled', 'search time')}. "
           "Press Refresh to get the newest.")
for n in res["notes"]:
    st.caption(f"ℹ️ {n}")
limiter.own_key_box()
if goal == "Internship":
    view = st.radio("View", ["Programs and deadlines", "Labs and professors"], horizontal=True, key="int_view",
                    label_visibility="collapsed")
    if view == "Programs and deadlines":
        place_ = state.get("country_name") or "Worldwide"
        st.markdown(f'<div class="sect">Internship programs · {ui.e(place_)} · summer {internships.target_year()}</div>',
                    unsafe_allow_html=True)
        st.caption("Each program page is found and read live. Dates and eligibility are copied from the page with a link, "
                   "never guessed. Many labs take interns by email without any posted dates; see Labs and professors.")
        if "int_programs" not in st.session_state:
            key_ = limiter.allow(len(internships.pick_seeds(state.get("country_code", ""))) + 2)
            if key_:
                bar_ = st.progress(0.0, text="Reading program pages...")
                st.session_state["int_programs"] = internships.find_programs(
                    state.get("country_code", ""), state.get("country_name", ""), core.field_query(state.get("field_name", "Computer Science")),
                    key_, on_progress=lambda i, n: bar_.progress(i / n, text=f"Program pages: {i} of {n}"))
                bar_.empty()
            else:
                st.session_state["int_programs"] = internships.find_programs(
                    state.get("country_code", ""), state.get("country_name", ""), core.field_query(state.get("field_name", "Computer Science")), "")
        progs_ = st.session_state["int_programs"]
        n_found = sum(1 for p in progs_ if p.get("status") == "found")
        n_dates = sum(1 for p in progs_ if p.get("window"))
        st.markdown(f"""
<div class="tiles">
  <div class="tile"><div class="n">{len(progs_)}</div><div class="l">Programs checked</div></div>
  <div class="tile"><div class="n">{n_found}</div><div class="l">Pages read</div></div>
  <div class="tile"><div class="n">{n_dates}</div><div class="l">With dates found</div></div>
</div>""", unsafe_allow_html=True)
        g1, g2 = st.columns(2)
        only_dates = g1.toggle("Only programs with dates found", value=False)
        only_cur = g2.toggle(f"Only pages that mention {internships.target_year()}", value=False)
        shown_ = 0
        for p in sorted(progs_, key=lambda x: (x.get("status") != "found", not x.get("window"))):
            if only_dates and not p.get("window"):
                continue
            if only_cur and str(internships.target_year()) not in (p.get("year_note") or "") :
                continue
            if only_cur and "\u26a0" in (p.get("year_note") or ""):
                continue
            st.markdown(ui.internship_card(p), unsafe_allow_html=True)
            shown_ += 1
        if not shown_:
            st.info("No program matches these filters. Turn one off to see more.")
        if not brave_key:
            st.caption("Tip: dates and eligibility fill in automatically once a search key is added to the app.")
        st.stop()

if not rows:
    st.warning(
        f"No professors matched. {res['n_papers']} recent papers were read and {res['dropped']} people were "
        "filtered out (students, or moved elsewhere). Try: remove the subfield, lower the minimum h-index "
        "under Advanced options, pick a wider place, or search worldwide.")
    st.stop()

if res.get("best_sim", 1) < 0.08:
    st.warning("These matches are weak. Your description may be too general. Name the exact problem, "
               "methods and data (for example: \"small language models for on-device question answering\").")

# contact details for everyone: runs once per search (University mode loads them on request)
if "contacts" not in st.session_state and not uni_mode:
    key_ = limiter.allow(len(rows))
    bar = st.progress(0.0, text="Collecting contact details...")
    st.session_state["contacts"] = core.enrich_contacts(
        rows, key_, on_progress=lambda i, n: bar.progress(i / n, text=f"Contact details: {i} of {n}"),
        mailto=st.session_state.get("_mailto", ""), start=start)
    bar.empty()
contacts = st.session_state.get("contacts", {})
n_mail = sum(1 for c in contacts.values() if c.get("email"))

st.markdown(f"""
<div class="tiles">
  <div class="tile"><div class="n">{len(rows)}</div><div class="l">Professors matched</div></div>
  <div class="tile"><div class="n">{len(res['universities'])}</div><div class="l">Universities</div></div>
  <div class="tile"><div class="n">{n_mail}</div><div class="l">Emails found</div></div>
  <div class="tile"><div class="n">{res['n_papers']}</div><div class="l">Recent papers scanned</div></div>
</div>""", unsafe_allow_html=True)
domains = {r["institution"]: r.get("inst_domain", "") for r in rows}
st.markdown('<div class="sect">Universities in your results</div>' + ui.university_strip(res["universities"], domains),
            unsafe_allow_html=True)
if not brave_key and n_mail < len(rows):
    st.caption("Tip: every card has direct links (official page, LinkedIn, Scholar). "
               "Adding a search key to the app makes it read official pages for more emails.")


def links_for(r):
    return core.contact_links(r["name"], r["institution"], r.get("inst_domain", ""),
                              r.get("orcid", ""), r["author_id"])


if uni_mode:
    tab_prog, tab_prof, tab_uni, tab_table, tab_info = st.tabs(
        ["Programs and requirements", "Professors", "Universities chart", "Table and export", "About"])
else:
    tab_prof, tab_uni, tab_table, tab_info = st.tabs(["Professors", "Universities", "Table and export", "About"])
    tab_prog = None

N_PROG = 12
if uni_mode:
    with tab_prog:
        st.markdown("#### Universities ranked by research match")
        st.caption(f"The {N_PROG} universities whose professors match your topic best"
                   + (f", checked for a {start} start" if start else "") +
                   ". Requirements are read from each university's own pages. They can be out of date, "
                   "so confirm on the official page before you apply.")
        unis = res["universities"][:N_PROG]
        if "programs" not in st.session_state:
            key_ = limiter.allow(len(unis))
            if key_:
                bar = st.progress(0.0, text="Reading admission pages...")
                st.session_state["programs"] = programs.enrich_programs(
                    [{"university": x["university"], "domain": domains.get(x["university"], "")} for x in unis],
                    core.field_query(state["summary"].get("Field", "")), key_, start,
                    on_progress=lambda i, n: bar.progress(i / n, text=f"Admission pages: {i} of {n}"))
                bar.empty()
            else:
                st.session_state["programs"] = {}
        progs = st.session_state["programs"]
        fa, fb = st.columns(2)
        only_term = fa.toggle("Only universities with my start term", value=False,
                              help="Hide universities where the pages checked show no intake for your season.")
        only_nogre = fb.toggle("Only where GRE is not required", value=False)
        shown_u = 0
        for x in unis:
            info = progs.get(x["university"]) or {"status": "no_key"}
            icon, msg = programs.term_check(info, start)
            if only_term and icon != "✅":
                continue
            if only_nogre and info.get("gre") not in ("Not required", "Not accepted", "Optional"):
                continue
            profs = [p for p in rows if p["institution"] == x["university"]]
            dom = domains.get(x["university"], "")
            st.markdown(ui.program_card(x, dom, info, programs.program_links(x["university"], core.field_query(state["summary"].get("Field", "")), dom),
                                        profs, icon, msg), unsafe_allow_html=True)
            shown_u += 1
        if not shown_u:
            st.info("No university matches these switches. Turn one off to see more.")
        if not brave_key:
            st.caption("Tip: requirements are filled in automatically once a search key is added to the app. "
                       "Until then, each card has search links for admissions, deadlines and funding.")

with tab_prof:
    if uni_mode and "contacts" not in st.session_state:
        st.info("Emails, labs and recruiting signals are loaded on request so the program list stays fast.")
        if st.button("Load emails, labs and recruiting info"):
            key_ = limiter.allow(len(rows))
            bar = st.progress(0.0, text="Collecting contact details...")
            st.session_state["contacts"] = core.enrich_contacts(
                rows, key_, on_progress=lambda i, n: bar.progress(i / n, text=f"Contact details: {i} of {n}"),
                mailto=st.session_state.get("_mailto", ""), start=start)
            st.rerun()
    f1, f2, f3, f4, f5, f6 = st.columns([2, 1, 1, 1, 1, 1])
    pick = f1.selectbox("University", ["All universities"] + [u["university"] for u in res["universities"]])
    only_mail = f2.toggle("Only with email", value=False)
    hide_no = f3.toggle("Hide not recruiting", value=False)
    only_fund = f4.toggle("Only funded", value=False, help="Professors with an active US NSF award")
    only_rec = f6.toggle("Only recruiting", value=False,
                         help="Pages say they are looking for students, or mention your start term")
    only_lab = f5.toggle("Only with a lab", value=False, help="Professors whose lab or group we could identify")
    only_int = st.toggle("Only pages that mention interns", value=False,
                         help="Professor or lab page talks about interns, summer students or research assistants") if goal == "Internship" else False
    def _ok(r):
        c = contacts.get(r["author_id"], {})
        if pick != "All universities" and r["institution"] != pick:
            return False
        if only_mail and not c.get("email"):
            return False
        if hide_no and (c.get("recruiting") or {}).get("status") == "not_recruiting":
            return False
        if only_fund and not c.get("funding"):
            return False
        if only_rec and not ((c.get("recruiting") or {}).get("status") == "recruiting" or c.get("cycle")):
            return False
        if only_lab and not ui.lab_list(r, c):
            return False
        if only_int and not c.get("intern"):
            return False
        return True
    shown = [r for r in rows if _ok(r)]
    st.caption(f"Showing {len(shown)} professors, best match first.")
    for r in shown:
        c = contacts.get(r["author_id"], {})
        st.markdown(ui.professor_card(r, c, links_for(r)), unsafe_allow_html=True)
        with st.expander("Why this match: recent papers"):
            for p in r["top_papers"]:
                venue = f", {p['venue']}" if p["venue"] else ""
                st.markdown(f"- [{p['title']}]({p['url']}) ({p['year']}{venue})")

with tab_uni:
    unis_df = pd.DataFrame(res["universities"])
    st.markdown("#### Universities ranked by research match")
    st.caption("A longer bar means professors there work closer to your topic. "
               "The number at the end of each bar is how many matching professors were found.")
    show = unis_df.head(15).copy()
    show["label"] = show["professors"].map(lambda n: f"{n} professor" + ("" if n == 1 else "s"))
    order = list(show["university"])
    ysort = alt.Y("university:N", sort=order, title=None,
                  axis=alt.Axis(labelLimit=420, labelFontSize=13, ticks=False, domain=False))
    bars = alt.Chart(show).mark_bar(cornerRadiusEnd=4, height=22).encode(
        y=ysort,
        x=alt.X("research_match:Q", title="Research match (100 = closest match found)",
                scale=alt.Scale(domain=[0, 115]), axis=alt.Axis(values=[0, 25, 50, 75, 100])),
        color=alt.Color("research_match:Q", scale=alt.Scale(range=["#CBB8FF", "#8F6CFF", "#5B3AE6"], domain=[0, 110]),
                        legend=None),
        tooltip=[alt.Tooltip("university:N", title="University"),
                 alt.Tooltip("research_match:Q", title="Research match"),
                 alt.Tooltip("professors:Q", title="Professors"),
                 alt.Tooltip("papers:Q", title="Papers"),
                 alt.Tooltip("best_professor:N", title="Best match")],
    )
    text = alt.Chart(show).mark_text(align="left", dx=6, fontSize=13, color="#1F2340").encode(
        y=ysort, x="research_match:Q", text="label:N")
    st.altair_chart((bars + text).properties(height=max(120, 38 * len(show) + 40)), width="stretch")
    if len(unis_df) > 15:
        st.caption(f"Showing the top 15 of {len(unis_df)} universities. The full list is below.")
    st.caption("Research fit only. It does not predict admission.")
    st.dataframe(unis_df.rename(columns={
        "university": "University", "research_match": "Research match", "professors": "Professors",
        "papers": "Papers", "best_professor": "Best match"}), hide_index=True, width="stretch")

with tab_table:
    today = date.today().isoformat()
    records = []
    for r in rows:
        c = contacts.get(r["author_id"], {})
        lk = {l["label"]: l["url"] for l in links_for(r)}
        ps = [f"{p['title']} ({p['year']}) {p['url']}" for p in r["top_papers"]]
        ps += [""] * (3 - len(ps))
        records.append({
            "Rank": r["rank"], "Professor": r["name"], "University": r["institution"],
            "Email": c.get("email", ""), "Email source": c.get("source", ""),
            "Official page search": lk["Official page"], "LinkedIn search": lk["LinkedIn"],
            "Google Scholar": lk["Google Scholar"], "ORCID": lk.get("ORCID", ""),
            "Mentions start term": c.get("cycle", ""),
            "Mentions interns": (c.get("intern") or {}).get("text", ""),
            "Taking students": (c.get("recruiting") or {}).get("status", "unknown"),
            "Recruiting evidence": (c.get("recruiting") or {}).get("snippet", ""),
            "NSF funding": (f"{c['funding']['count']} active, ${c['funding']['total']:,}, ends {c['funding']['ends']}"
                            if c.get("funding") else ""),
            "Lab / group": "; ".join(l["name"] for l in ui.lab_list(r, c)),
            "Lab website": next((l["url"] for l in ui.lab_list(r, c) if l["url"]), ""),
            "Lab type": next((l["kind"] for l in ui.lab_list(r, c)), ""),
            "Also affiliated with": "; ".join(r.get("other_orgs") or []),
            "Career stage": (f"{c['career']['label']} (~{c['career']['years']} yrs)" if c.get("career") else ""),
            "Shared topics": ", ".join(r.get("why") or []),
            "Research match": r["fit_score"], "h-index": r["h_index"], "Matching papers": r["n_papers"],
            "Latest paper": r["latest_year"], "Paper 1": ps[0], "Paper 2": ps[1], "Paper 3": ps[2],
            "Data pulled on": today,
        })
    df = pd.DataFrame(records)
    st.dataframe(df, hide_index=True, width="stretch")
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name="Professors")
        ws = xw.sheets["Professors"]
        wide = {"Paper 1", "Paper 2", "Paper 3", "Professor", "University", "Email", "Email source", "Lab website"}
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 34 if col[0].value in wide else 16
        ws.freeze_panes = "C2"
    d1, d2 = st.columns(2)
    d1.download_button("Download Excel", buf.getvalue(), "professor_leads.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    d2.download_button("Download CSV", df.to_csv(index=False).encode("utf-8-sig"),
                       "professor_leads.csv", "text/csv")

    if uni_mode and st.session_state.get("programs"):
        st.markdown("#### Program requirements")
        prow = []
        for x in res["universities"][:N_PROG]:
            i = st.session_state["programs"].get(x["university"]) or {}
            ic, msg = programs.term_check(i, start)
            prow.append({"University": x["university"], "Research match": x["research_match"], "Professors": x["professors"],
                         "Start term check": msg, "Intake terms": ", ".join(i.get("terms") or []),
                         "Deadlines mentioned": "; ".join(d["date"] for d in i.get("deadlines") or []),
                         "GRE": i.get("gre", ""), "English test": " / ".join(t for t in (i.get("toefl"), i.get("ielts")) if t),
                         "Minimum GPA": i.get("gpa", ""), "Application fee": i.get("fee", ""),
                         "Documents": ", ".join(i.get("documents") or []), "How admission works": " | ".join(i.get("style") or []),
                         "Program page": i.get("url", "")})
        pdf = pd.DataFrame(prow)
        st.dataframe(pdf, hide_index=True, width="stretch")
        st.download_button("Download program requirements (CSV)", pdf.to_csv(index=False).encode("utf-8-sig"),
                           "program_requirements.csv", "text/csv")

with tab_info:
    st.markdown("""
**How the match works:** your topic and summary are compared with the titles and abstracts of recent papers, then the
likely senior authors are ranked. People who look like students (low h-index, never last author) and people whose latest
university is elsewhere are dropped.

**Where contact details come from:** a public email from the professor's ORCID record, or one published on their official
university page. Addresses are never guessed. If none is public, the card gives direct links (official page, LinkedIn,
Google Scholar, DBLP, ORCID) so you can still reach them.

**Badges:** "Recruiting" comes from wording on the professor's official page (for example "I am looking for PhD students"), so it is
best-effort. Hover over a badge to see the exact sentence. "NSF funded" lists active awards in the US National Science Foundation
database. Other funders are not included. "Program requirements" are read automatically from university pages and can be outdated or incomplete. "Career stage" is estimated from the year of the first indexed paper. "Lab / group" comes from the affiliation lines printed on their papers and from lab links on their official page; a professor can have no lab listed even if one exists.

**Every result is a lead.** The data comes from OpenAlex and can be out of date. Check the official page before writing.

**Not included:** admission chances or visa advice.
""")
st.markdown('<div class="foot">Gradvia · open research data · results are leads, not guarantees</div>',
            unsafe_allow_html=True)
