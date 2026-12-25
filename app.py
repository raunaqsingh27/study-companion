import os

import streamlit as st
from dotenv import load_dotenv

from study.embed import GeminiEmbedder
from study.store import Store

load_dotenv()
st.set_page_config("Study companion")
st.title("Study companion")

if not os.getenv("GEMINI_API_KEY") or not os.getenv("DATABASE_URL"):
    st.error("Copy .env.example to .env and fill it in, then restart.")
    st.stop()

store = Store(os.environ["DATABASE_URL"], GeminiEmbedder())

with st.sidebar:
    with st.form("new_subject", clear_on_submit=True):
        name = st.text_input("New subject", placeholder="DBMS")
        if st.form_submit_button("Create subject") and name.strip():
            store.create_subject(name)
    subjects = store.subjects()
    subject = st.selectbox("Subject", list(subjects))

if not subject:
    st.info("Create a subject in the sidebar to begin.")
    st.stop()

files = st.file_uploader(f"Notes for {subject}", type="pdf",
                         accept_multiple_files=True)
if st.button("Add notes", disabled=not files):
    for file in files:
        try:
            with st.spinner(f"Reading {file.name}"):
                n = store.add_document(subjects[subject], file.name, file.getvalue())
            st.success(f"{file.name}: " + (f"added {n} chunks" if n else "already added"))
        except Exception as e:
            st.error(f"{file.name}: {e}")

question = st.text_input("Search your notes")
if question.strip():
    results = store.search(subjects[subject], question)
    if not results:
        st.info("No notes in this subject yet.")
    for filename, page, text, score in results:
        with st.expander(f"{filename}, page {page} (similarity {score:.2f})"):
            st.text(text)

store.close()
