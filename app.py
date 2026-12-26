import os

import streamlit as st
from dotenv import load_dotenv

from study.auth import load_secrets, sign_in
from study.chat import ChatLLM, build_prompt, make_sources, standalone_question
from study.embed import GeminiEmbedder
from study.quiz_ui import show_quiz
from study.store import Store

load_dotenv()
st.set_page_config("Study companion")
st.title("Study companion")
load_secrets()
owner = sign_in()

if not os.getenv("GEMINI_API_KEY") or not os.getenv("DATABASE_URL"):
    st.error("Copy .env.example to .env and fill it in, then restart.")
    st.stop()

store = Store(os.environ["DATABASE_URL"], GeminiEmbedder(), owner)


def show_sources(sources):
    if sources:
        with st.expander("Sources"):
            for s in sources:
                st.markdown(f"**[{s['n']}] {s['file']}, page {s['page']}**")
                st.text(s["text"])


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
subject_id = subjects[subject]

with st.sidebar:
    mode = st.radio("Mode", ["Chat", "Quiz"], horizontal=True)
    files = st.file_uploader(f"Notes for {subject}", type="pdf",
                             accept_multiple_files=True)
    if st.button("Add notes", disabled=not files):
        for file in files:
            try:
                with st.spinner(f"Reading {file.name}"):
                    n = store.add_document(subject_id, file.name, file.getvalue())
                st.success(f"{file.name}: " + (f"added {n} chunks" if n else "already added"))
            except Exception as e:
                st.error(f"{file.name}: {e}")
    if st.button("Clear chat"):
        store.clear_history(subject_id)

if mode == "Quiz":
    show_quiz(store, subject_id)
    store.close()
    st.stop()

history = store.history(subject_id)
for role, content, sources in history:
    with st.chat_message(role):
        st.markdown(content)
        show_sources(sources)

if question := st.chat_input(f"Ask about {subject}"):
    st.chat_message("user").markdown(question)
    with st.chat_message("assistant"):
        try:
            llm = ChatLLM()
            with st.spinner("Searching your notes"):
                query = standalone_question(llm, history, question)
                sources = make_sources(store.search(subject_id, query))
            if not sources:
                st.info("Add some notes to this subject first.")
            else:
                answer = st.write_stream(llm.stream(build_prompt(history, question, sources)))
                show_sources(sources)
                if answer:  # save only complete turns
                    store.save_turn(subject_id, question, answer, sources)
        except Exception as e:
            st.error(f"Couldn't answer: {e}")

store.close()
