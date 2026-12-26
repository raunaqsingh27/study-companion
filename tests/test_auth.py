import os
import uuid

from study.auth import allowed
from study.store import Store


def test_allow_list():
    assert allowed("A@x.com", "a@x.com, b@x.com")
    assert not allowed("c@x.com", "a@x.com")
    assert not allowed("a@x.com", "")


def test_users_only_see_their_own_subjects():
    name = f"test-{uuid.uuid4()}"
    a, b = (Store(os.environ["DATABASE_URL"], None, f"{name}-{u}") for u in "ab")
    try:
        a.create_subject(name)
        assert name in a.subjects() and name not in b.subjects()
        b.create_subject(name)
        assert a.subjects()[name] != b.subjects()[name]
    finally:
        a.db.execute("DELETE FROM subjects WHERE name=%s", (name,))
        a.close()
        b.close()
