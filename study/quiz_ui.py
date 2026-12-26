import streamlit as st

from .chat import ChatLLM
from .quiz import generate

SIZE = 5


def show_quiz(store, subject_id: int):
    key = f"quiz_{subject_id}"
    if st.button("New quiz"):
        try:
            with st.spinner("Preparing questions"):
                items = store.due_questions(subject_id, SIZE)
                if len(items) < SIZE:
                    generate(ChatLLM(), store, subject_id)
                    items = store.due_questions(subject_id, SIZE)
            if items:
                st.session_state[key] = {"items": items, "i": 0,
                                         "choice": None, "score": 0}
            else:
                st.warning("No questions made. Add notes, or try again.")
        except Exception as e:
            st.error(f"Couldn't make a quiz: {e}")

    quiz = st.session_state.get(key)
    if quiz and quiz["i"] < len(quiz["items"]):
        q = quiz["items"][quiz["i"]]
        st.caption(f"Question {quiz['i'] + 1} of {len(quiz['items'])} · {q['topic']}")
        st.markdown(f"**{q['question']}**")
        answered = quiz["choice"] is not None
        choice = st.radio("Options", q["options"], index=None, key=f"q{q['id']}",
                          disabled=answered, label_visibility="collapsed")
        if not answered:
            if st.button("Check", disabled=choice is None):
                right = q["options"].index(choice) == q["answer"]
                store.record_answer(q["id"], right)
                quiz["choice"] = choice
                quiz["score"] += right
                st.rerun()
        else:
            right_text = q["options"][q["answer"]]
            if quiz["choice"] == right_text:
                st.success("Correct")
            else:
                st.error(f"Not quite. Answer: {right_text}")
            st.write(q["explanation"])
            st.caption(f"{q['file']}, page {q['page']}")
            if st.button("Next"):
                quiz["i"] += 1
                quiz["choice"] = None
                st.rerun()
    elif quiz:
        st.success(f"Score: {quiz['score']} of {len(quiz['items'])}")

    scores = store.topic_scores(subject_id)
    if scores:
        st.subheader("Your topics, weakest first")
        st.table([{"Topic": t, "Correct": f"{c} of {n}"} for t, c, n in scores])
