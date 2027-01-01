"""Daily limit for the shared search key, and an option to use your own key.

Why: every visitor of the public app would otherwise spend the same free search quota.
- Each visitor gets a few "deep lookups" per day (emails, admission pages, internship pages).
- The whole app also has a daily cap on search calls, so the key is never used up in one day.
- A visitor can paste their own Brave Search API key and then has no limit. The key stays in
  that visitor's session only. It is never saved or shared.

Settings (Streamlit Secrets or environment variables, all optional):
    DAILY_RUNS_PER_VISITOR   deep lookups per visitor per day   (default 3)
    GLOBAL_DAILY_CALLS       search calls for everyone per day  (default 200)

On your own PC, when a brave_key.txt file sits next to the app, no limit applies.
"""
import hashlib
import os
import threading
import time
import uuid

import streamlit as st

import finder_core as core

_CACHES = ("contacts", "programs", "int_programs", "uni_programs")


def _setting(name, default):
    v = os.environ.get(name, "")
    if not str(v).strip():
        try:
            v = st.secrets.get(name, "")
        except Exception:
            v = ""
    try:
        n = int(float(str(v).strip()))
        return n if n >= 0 else default
    except ValueError:
        return default


def per_visitor_runs():
    return _setting("DAILY_RUNS_PER_VISITOR", 3)


def global_calls():
    return _setting("GLOBAL_DAILY_CALLS", 200)


@st.cache_resource
def _store():
    return {"lock": threading.Lock(), "day": "", "visitors": {}, "calls": 0}


def _today():
    return time.strftime("%Y-%m-%d", time.gmtime())


def visitor_id():
    """Anonymous id: a hash of the visitor's network address (or a random id per session)."""
    ip = ""
    try:
        h = st.context.headers
        ip = (h.get("X-Forwarded-For") or h.get("X-Real-Ip") or "").split(",")[0].strip()
    except Exception:
        ip = ""
    if not ip:
        if "_vid" not in st.session_state:
            st.session_state["_vid"] = "s-" + uuid.uuid4().hex
        ip = st.session_state["_vid"]
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


def _local_key_file():
    return os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "brave_key.txt"))


def own_key():
    return (st.session_state.get("user_brave_key") or "").strip()


_MSG = {
    "visitor": ("You have used today's free lookups for emails, deadlines and program pages. "
                "This search shows links only. Come back tomorrow, or use your own key in the box above "
                "for no limit."),
    "global": ("The shared search key has reached its limit for today. This search shows links only. "
               "Try again tomorrow, or use your own key in the box above for no limit."),
}


def allow(cost):
    """Return the key to use for one deep lookup that needs about `cost` search calls.

    An empty string means: do not use web search for this run (links are shown instead).
    Call from the main script thread only.
    """
    mine = own_key()
    if mine:
        return mine
    key = core.get_brave_key()
    if not key:
        return ""
    if _local_key_file():
        return key
    cost = max(int(cost), 1)
    s = _store()
    vid = visitor_id()
    reason = ""
    with s["lock"]:
        today = _today()
        if s["day"] != today:
            s["day"], s["visitors"], s["calls"] = today, {}, 0
        used = s["visitors"].get(vid, 0)
        if used >= per_visitor_runs():
            reason = "visitor"
        elif s["calls"] + cost > global_calls():
            reason = "global"
        else:
            s["visitors"][vid] = used + 1
            s["calls"] += cost
            return key
    st.warning("⏳ " + _MSG[reason])
    return ""


def left_today():
    """(runs left for this visitor, search calls left for everyone) today."""
    s = _store()
    with s["lock"]:
        if s["day"] != _today():
            return per_visitor_runs(), global_calls()
        return (max(per_visitor_runs() - s["visitors"].get(visitor_id(), 0), 0),
                max(global_calls() - s["calls"], 0))


def own_key_box():
    """A small box where a visitor can paste their own search key to remove the daily limit."""
    if _local_key_file() and not own_key():
        return
    mine = own_key()
    with st.expander("🔑 Use your own search key (no daily limit)", expanded=False):
        if mine:
            st.success("Using your own key. No daily limit applies in this session.")
            if st.button("Remove my key"):
                st.session_state.pop("user_brave_key", None)
                for k in _CACHES:
                    st.session_state.pop(k, None)
                st.rerun()
            return
        runs, calls = left_today() if core.get_brave_key() else (0, 0)
        if core.get_brave_key():
            st.caption(f"Free lookups left for you today: {runs} (shared daily pool left: {calls} search calls). "
                       "Limits reset every day.")
        st.caption("Emails, deadlines and program pages are read with a web search key. You can get your own "
                   "Brave Search API key at brave.com/search/api and paste it here. It stays in this browser "
                   "session only. It is not saved or shared, and it closes when you close the page.")
        val = st.text_input("Your Brave Search API key", type="password", key="_own_key_input")
        if st.button("Use my key"):
            if len(val.strip()) < 10:
                st.error("That does not look like a key.")
            else:
                st.session_state["user_brave_key"] = val.strip()
                for k in _CACHES:
                    st.session_state.pop(k, None)
                st.rerun()
