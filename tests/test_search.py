from study.store import fuse


def test_chunk_found_by_both_searches_ranks_first():
    a, b, c = [(i, "f.pdf", i, "text", 0) for i in (1, 2, 3)]
    assert [row[1] for row in fuse([[a, b], [c, b]])][0] == 2
