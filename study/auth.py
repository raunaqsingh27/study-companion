"""Google login through Streamlit. Closed unless configured."""
import os

import streamlit as st


def load_secrets():
    """On the cloud, settings come from secrets instead of .env."""
    try:
        for key, value in st.secrets.items():
            if isinstance(value, str):
                os.environ.setdefault(key, value)
    except FileNotFoundError:
        pass


def allowed(email: str, allow_list: str) -> bool:
    """An empty list allows nobody, so strangers can't use up your API quota."""
    return email.lower() in {e.strip().lower() for e in allow_list.split(",") if e.strip()}


def sign_in() -> str:
    """Returns who owns the data for this session, or stops the page."""
    try:
        configured = "auth" in st.secrets
    except FileNotFoundError:
        configured = False
    if not configured:
        if os.getenv("ALLOW_NO_LOGIN") == "1":  # for your own computer only
            return os.getenv("OWNER", "local")
        st.error("Login isn't configured.")
        st.stop()
    if not st.user.is_logged_in:
        st.button("Log in with Google", on_click=st.login)
        st.stop()
    email = str(st.user.email).lower()
    st.sidebar.caption(email)
    st.sidebar.button("Log out", on_click=st.logout)
    if not allowed(email, os.getenv("ALLOWED_EMAILS", "")):
        st.error("This account hasn't been invited.")
        st.stop()
    return email
