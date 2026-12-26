import json
import os
import uuid

from study import store as store_module
from study.quiz import parse_questions, schedule
from test_store import FakeEmbedder

Q = {"source": 1, "topic": "acid", "question": "?", "options": list("abcd"),
     "answer": 2, "explanation": "because"}


def test_schedule():
    assert schedule(0, True) == (1, 1)
    assert schedule(3, False) == (0, 0)


def test_bad_model_output_is_rejected():
    bad = [dict(Q, answer=9), dict(Q, source=5), dict(Q, options=["a"] * 4), {}]
    good = parse_questions("Sure! " + json.dumps(bad + [Q]), 1)
    assert len(good) == 1 and good[0]["options"][good[0]["answer"]] == "c"
    assert parse_questions("no json", 1) == []


def test_missed_question_stays_due(monkeypatch):
    s = store_module.Store(os.environ["DATABASE_URL"], FakeEmbedder())
    name = f"test-{uuid.uuid4()}"
    s.create_subject(name)
    i = s.subjects()[name]
    monkeypatch.setattr(store_module, "read_pages", lambda data: [(1, "text")])
    try:
        s.add_document(i, "a.pdf", b"x")
        s.add_question(i, s.source_chunks(i)[0][0], Q)
        question_id = s.due_questions(i)[0]["id"]
        s.record_answer(question_id, False)
        assert s.due_questions(i)
        s.record_answer(question_id, True)
        assert s.due_questions(i) == []
        assert s.topic_scores(i)[0][1:] == (1, 2)
    finally:
        s.db.execute("DELETE FROM subjects WHERE name=%s", (name,))
        s.close()
