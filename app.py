"""
Gradvia - Streamlit app

Run:  py -m streamlit run app.py

Page 1 (search_page.py): choose goal, field, place and topic.
Page 2 (results_page.py): professors, emails, university ranking, export.
"""
import streamlit as st

st.set_page_config(page_title="Gradvia", page_icon="🎓", layout="wide")

# Keep what the person typed or chose when they move between pages, so "Edit search" finds every answer still in place.
for _k in list(st.session_state.keys()):
    if _k.startswith(("f_", "k_", "region_", "city_", "lang_", "mailto")):
        st.session_state[_k] = st.session_state[_k]

pages = [
    st.Page("search_page.py", title="Search", icon="🔎", default=True),
    st.Page("results_page.py", title="Results", icon="📋", url_path="results"),
    st.Page("universities_page.py", title="Programs", icon="🏛️", url_path="programs"),
]
st.navigation(pages, position="hidden").run()
