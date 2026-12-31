"""
Gradvia - Streamlit app

Run:  py -m streamlit run app.py

Page 1 (search_page.py): choose goal, field, place and topic.
Page 2 (results_page.py): professors, emails, university ranking, export.
"""
import streamlit as st

st.set_page_config(page_title="Gradvia", page_icon="🎓", layout="wide")

pages = [
    st.Page("search_page.py", title="Search", icon="🔎", default=True),
    st.Page("results_page.py", title="Results", icon="📋", url_path="results"),
    st.Page("universities_page.py", title="Programs", icon="🏛️", url_path="programs"),
]
st.navigation(pages, position="hidden").run()
