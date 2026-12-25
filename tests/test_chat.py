import os
import uuid

from study.chat import build_prompt, make_sources, standalone_question
from study.store import Store


class FakeLLM:
    def generate(self, prompt):
        self.prompt = prompt
        return "What is a deadlock condition?"


def test_follow_up_is_rewritten_using_history():
    llm = FakeLLM()
    assert standalone_question(llm, [], "why?") == "why?"
    history = [("user", "Explain deadlock", [])]
    assert "deadlock" in standalone_question(llm, history, "why?")
    assert "Explain deadlock" in llm.prompt


def test_prompt_has_page_numbers():
    sources = make_sources([("os.pdf", 7, "Deadlock text", 0.9)])
    assert "[1] os.pdf, page 7" in build_prompt([], "q", sources)


def test_memory_is_saved_per_subject():
    store = Store(os.environ["DATABASE_URL"], embedder=None)
    a, b = (f"test-{uuid.uuid4()}" for _ in range(2))
    store.create_subject(a)
    store.create_subject(b)
    ids = store.subjects()
    try:
        store.save_turn(ids[a], "q", "answer [1]", [{"n": 1}])
        assert [r[0] for r in store.history(ids[a])] == ["user", "assistant"]
        assert store.history(ids[b]) == []
    finally:
        store.db.execute("DELETE FROM subjects WHERE name IN (%s, %s)", (a, b))
        store.close()
