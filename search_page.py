"""Page 1: landing + search form."""
import time
from datetime import date

import requests
import streamlit as st
import streamlit.components.v1 as components

import finder_core as core
import i18n
import photos
import programs
import safety
import spell
import ui

ALL_REGIONS = "All states / regions"
ALL_CITIES = "All cities"


@st.cache_data(show_spinner=False, ttl=3600)
def cached_subfields(field_id, mailto):
    return core.get_subfields(field_id, mailto)


@st.cache_data(show_spinner=False, ttl=3600)
def cached_places(country_code, mailto):
    return core.get_places(country_code, mailto)


def mask_field(key):
    """Runs when a box changes: abusive words become stars so nobody can read them."""
    new, changed = safety.mask_offensive(st.session_state.get(key, ""))
    if changed:
        st.session_state[key] = new
    st.session_state["masked_" + key] = changed


FORM_KEYS = ("f_goal", "f_start", "f_level", "f_qual", "f_nuni", "f_field", "f_subs", "f_country", "f_since", "f_top", "f_minh", "f_pages", "f_uni",
             "k_topic", "k_about", "k_past")


def reset_form():
    """Clears every input back to its starting value (runs before the page redraws)."""
    for k in list(st.session_state.keys()):
        if k in FORM_KEYS or k.startswith(("region_", "city_", "masked_")):
            del st.session_state[k]


def apply_spell(key):
    text = st.session_state.get(key, "")
    st.session_state[key] = spell.apply_fixes(text, spell.find_typos(text))


def spell_help(key):
    """Shows likely typos under a box, with one button to fix them all."""
    typos = spell.find_typos(st.session_state.get(key, ""))
    if not typos:
        return
    shown = ", ".join(f"{t['word']} → {t['fix']}" for t in typos[:8]) + (" ..." if len(typos) > 8 else "")
    ui.msg("warn", f"✏️ Possible typos: {shown}")
    st.button(f"Fix {len(typos)} spelling mistake" + ("s" if len(typos) != 1 else ""), key=f"fix_{key}",
              on_click=apply_spell, args=(key,))


def masked_notice(key):
    if st.session_state.get("masked_" + key):
        ui.msg("bad", "🚫 Offensive words were hidden with ***. Please rewrite your text without them.")


ui.inject()
ui.nav()
components.html(safety.live_mask_script(), height=0)

MODE = st.session_state.get("f_goal", "PhD")
_pm = ui.mode_of(MODE)
try:
    _photos = photos.slides_nowait(_pm)
except Exception:
    _photos = []
st.markdown(ui.mode_style(MODE) + ui.hero_html(MODE, _photos), unsafe_allow_html=True)
if _photos:
    components.html(ui.bg_script(_photos, ui.mode_of(MODE)), height=0)
else:
    components.html(ui.CLEAR_JS, height=0)   # never leave another mode's photos behind
    if photos.loading(_pm):
        @st.fragment(run_every=2)
        def _wait_for_photos():
            if not photos.loading(_pm):
                st.rerun()   # photos are ready: redraw the page once with them
        _wait_for_photos()
st.markdown(ui.slider_html(MODE), unsafe_allow_html=True)

_, mid, _ = st.columns([1, 4, 1])
with mid:
    _lc1, _lc2 = st.columns([2, 3])
    i18n.picker(_lc1)
    t = i18n.t
    with st.container(border=True):
        _ft, _fs = ui.MODES[ui.mode_of(MODE)]["form"]
        st.markdown(f'<span class="formmark"></span><div class="formtitle">{t(_ft)}</div><div class="formsub">{t(_fs)}</div>',
                    unsafe_allow_html=True)
        goal = st.radio(t("I am looking for"), ["PhD", "Internship", "University programs"], horizontal=True,
                        format_func=lambda g: t("Universities") if g == "University programs" else t(g),
                        key="f_goal",
                        help="PhD: professors to contact. Internship: professors for a short stay. "
                             "Universities: which universities offer the PhD, when, and what they require.")
        start = ""
        if goal != "Internship":
            start = st.selectbox(t("When do you want to start?"), core.start_terms(), key="f_start",
                                 help="We look for professors and programs for this intake.")

        qual, level = "", "phd"
        if goal == "University programs":
            level = st.radio(t("Course level"), list(programs.LEVELS), horizontal=True, key="f_level",
                             format_func=lambda k: t({"phd": "PhD (doctorate)", "master": "Master's", "bachelor": "Bachelor's",
                                                      "diploma": "Diploma or certificate"}[k]),
                             help="Which courses to look up on each university's pages.")
            if level == "phd":
                _q = st.selectbox(t("Your highest qualification (finished or in progress, optional)"),
                                  ["Not selected", "Bachelor's (BTech, BSc, BCA, BE...)", "Master's (MTech, MSc, MCA, MS...)", "Other"],
                                  key="f_qual", help="We read each university's page to show whether your degree is enough. "
                                                     "Nothing is hidden; each card just gets one extra line.")
                qual = "bachelor" if _q.startswith("Bachelor") else "master" if _q.startswith("Master") else ""
        c1, c2 = st.columns(2)
        field_name = c1.selectbox(t("Field"), list(core.FIELDS), key="f_field",
                                  format_func=lambda n: t("All fields") if n == core.ALL_FIELDS else n)
        field_id = core.FIELDS[field_name]
        mailto = st.session_state.get("mailto", "")
        subs = cached_subfields(field_id, mailto)
        sub_names = c2.multiselect(t("Subfields (optional)"), list(subs),
                                   help="Narrow the field, for example Artificial Intelligence.", key="f_subs")

        UNI = goal == "University programs"
        topic = about = past = ""
        n_past = 0
        if not UNI:
            topic = st.text_input(t("Topic or keywords (optional)"), placeholder="e.g. large language models, AI in finance",
                                  key="k_topic", on_change=mask_field, args=("k_topic",))
            spell_help("k_topic")
            about = st.text_area(
                t("Describe your research area (required, any length)"), height=120,
                key="k_about", on_change=mask_field, args=("k_about",),
                placeholder="What problem do you work on, which methods or data do you use, and what do you want "
                            "to study next? Specific details give much better matches.\n\n"
                            "Example: I work on deep learning for medical image analysis, mainly segmentation of "
                            "chest X-rays with limited labels. I use transformers and self-supervised learning and "
                            "want to study how models stay reliable across hospitals.")
            masked_notice("k_about")
            st.markdown('<div class="mic-hint">🎙️ On a phone you can also tap the mic key on your keyboard to speak.</div>', unsafe_allow_html=True)
            n_words = len(about.split())
            if n_words == 0:
                ui.msg("idle", "Write as much or as little as you like. More detail gives sharper matches.")
            else:
                ok_text, why = core.check_text(about, "Your description", min_distinct=1)
                if not ok_text:
                    kind_icon = "🚫" if "offensive" in why else "❌"
                    ui.msg("bad", f"{kind_icon} Invalid text. {why}")
                elif core.specificity(about) < 6:
                    ui.msg("warn", f"⚠️ {n_words} words. Accepted. Adding the exact problem, methods or data "
                                   "(for example: small language models, distillation, on-device) gives sharper matches.")
                else:
                    ui.msg("good", f"✅ {n_words} words. Good.")

            spell_help("k_about")

            past = st.text_area(
                t("Your past work: papers or projects (optional, but it improves the match)"), height=110,
                key="k_past", on_change=mask_field, args=("k_past",),
                placeholder="One per line. A title, or 10 to 20 words about it.\n"
                            "Chest X-ray segmentation with limited labels using self-supervised transformers\n"
                            "Multilingual translator web app using retrieval and language models")
            masked_notice("k_past")
            n_past = len([ln for ln in past.splitlines() if ln.strip()])
            if n_past:
                ok_past, why_past = core.check_text(past, "Your past work", min_distinct=1)
                if ok_past:
                    ui.msg("good", f"✅ {n_past} item{'s' if n_past != 1 else ''} added. Each one helps find closer matches.")
                else:
                    ui.msg("bad", f"{'🚫' if 'offensive' in why_past else '❌'} Invalid text. {why_past}")
            masked_notice("k_topic")
            spell_help("k_past")
            if topic.strip():
                ok_topic, why_topic = core.check_text(topic, "Your topic", min_distinct=1)
                if not ok_topic:
                    ui.msg("bad", f"{'🚫' if 'offensive' in why_topic else '❌'} Invalid text. {why_topic}")

        p1, p2, p3 = st.columns(3)
        country_name = p1.selectbox(t("Country"), list(core.COUNTRIES), key="f_country")
        country_code = core.COUNTRIES[country_name]

        region, city = "", ""
        if country_code:
            with st.spinner("Loading places..."):
                places = cached_places(country_code, mailto)
            region_pick = p2.selectbox(t("State / region"), [ALL_REGIONS] + list(places),
                                       key=f"region_{country_code}")
            region = "" if region_pick == ALL_REGIONS else region_pick
            cities = places.get(region, []) if region else []
            city_pick = p3.selectbox(t("City"), [ALL_CITIES] + cities, disabled=not region,
                                     key=f"city_{country_code}_{region}")
            city = "" if city_pick == ALL_CITIES else city_pick
        else:
            p2.selectbox(t("State / region"), [ALL_REGIONS], disabled=True)
            p3.selectbox(t("City"), [ALL_CITIES], disabled=True)

        for _k, _v in (("f_since", date.today().year - 3), ("f_nuni", 20), ("f_top", 30), ("f_minh", 8), ("f_pages", 4), ("f_uni", True)):
            st.session_state.setdefault(_k, _v)   # starting values live in session state so they survive page changes
        with st.expander(t("Advanced options")):
            o1, o2 = st.columns(2)
            since_year = o1.number_input("Papers published since", 2015, date.today().year, key="f_since")
            if UNI:
                n_uni = o2.slider("How many universities to list", 5, 60, key="f_nuni")
                top, min_h, pages, uni_only = 30, 8, 4, True
            else:
                top = o2.slider("Max professors to show", 10, 60, key="f_top")
                min_h = o1.slider("Minimum h-index (filters out students)", 0, 30, key="f_minh")
                pages = o2.slider("Papers to scan (x100)", 1, 8, key="f_pages")
                uni_only = st.checkbox("Universities only (hide research councils and institutes)", key="f_uni")
            mailto = st.text_input("Your email (makes the data service faster)", key="mailto")

        b1, b2 = st.columns([3, 1])
        run = b1.button(t(ui.MODES[ui.mode_of(goal)]["button"]), type="primary", width="stretch")
        b2.button(t("↺ Reset"), width="stretch", on_click=reset_form,
                  help="Clear everything you typed and chose, and start again.")

        if run and UNI:
            try:
                uni_args = (field_id, [subs[n] for n in sub_names], country_code, region, city, int(since_year), n_uni, mailto)
                with st.spinner("Finding universities..."):
                    ur = core.browse_universities(*uni_args)
                place = ", ".join(x for x in [city, region, country_name if country_code else "Worldwide"] if x)
                st.session_state["uni_result"] = {
                    "unis": ur["unis"], "notes": ur["notes"], "start": start, "qual": qual, "level": level, "args": uni_args, "pulled": time.strftime("%d %b %Y, %H:%M"),
                    "summary": {"Looking for": "Universities", "Course": programs.level_words(level)[0], "Start": start, "Field": field_name,
                                "Subfields": ", ".join(sub_names) or "All", "Place": place}}
                st.session_state.pop("uni_programs", None)
                st.switch_page("universities_page.py")
            except requests.RequestException as e:
                st.error("Could not reach the research data service. Check your internet connection and try again.")
                st.caption(f"Details: {e}")
        elif run:
            past_text = ". ".join(ln.strip() for ln in past.splitlines() if ln.strip())
            interest = f"{topic}. {about}. {past_text}".strip(". ").strip()
            problem = None
            if not about.strip():
                problem = "Please describe your research area. Even one line is enough."
            for text, label, need in ((about, "Your description", 1), (topic, "Your topic", 1), (past_text, "Your past work", 1)):
                if problem is None and text.strip():
                    ok, msg = core.check_text(text, label, min_distinct=need)
                    if not ok:
                        problem = msg
            if problem:
                st.warning(problem)
            else:
                try:
                    search_kw = dict(
                        since_year=int(since_year), pages=pages, mailto=mailto,
                        field_id=field_id, subfield_ids=[subs[n] for n in sub_names],
                        country_code=country_code, region=region, city=city, top=top, min_h=min_h,
                        universities_only=uni_only)
                    with st.spinner("Searching recent papers and ranking professors..."):
                        res = core.search(interest, **search_kw)
                    place = ", ".join(x for x in [city, region, country_name if country_code else "Worldwide"] if x)
                    st.session_state["result"] = {
                        "res": res, "goal": goal, "args": (interest, search_kw), "pulled": time.strftime("%d %b %Y, %H:%M"),
                        "start": start, "country_code": country_code or "", "country_name": country_name if country_code else "",
                        "field_name": field_name,
                        "summary": {"Looking for": goal, **({"Start": start} if start else {}), "Field": field_name,
                                    "Subfields": ", ".join(sub_names) or "All",
                                    "Topic": topic or " ".join(about.split()[:8]) + "...",
                                    **({"Past work": f"{n_past} item" + ("s" if n_past != 1 else "")} if n_past else {}),
                                    "Place": place},
                    }
                    st.session_state.pop("contacts", None)
                    st.session_state.pop("programs", None)
                    st.session_state.pop("int_programs", None)
                    st.session_state["_mailto"] = st.session_state.get("mailto", "")
                    st.switch_page("results_page.py")
                except ValueError as e:
                    st.warning(str(e))
                except requests.RequestException as e:
                    st.error("Could not reach the research data service. Check your internet connection and try again.")
                    st.caption(f"Details: {e}")

st.markdown("""
<div class="trust"><span>🔒 No account, nothing stored</span><span>📚 Built on open research data (OpenAlex, ORCID)</span>
<span>✅ Emails only when publicly listed. Never guessed.</span></div>
<div class="foot">Results are leads. Always check the official page before you write. Background photos: Wikimedia Commons (hover or click the place name for credits).</div>
""", unsafe_allow_html=True)
