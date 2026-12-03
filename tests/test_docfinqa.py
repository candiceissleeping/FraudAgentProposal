"""Unit tests for the DocFinQA pilot helpers (no data, no model calls)."""
from experiment.docfinqa import pilot, score


def test_score_rounding_and_scale():
    assert score.match("17.4%", "17%")            # within the rounding of the gold answer
    assert score.match("0.174", "17%")            # fraction vs percent
    assert score.match("-864.3", "-864")
    assert score.match("$1,234.5", "1234.5")
    assert score.match("73,600", "$ 73576 thousand")   # within 1%
    assert not score.match("70", "68.92%")
    assert not score.match("29.6", "29")
    assert not score.match(None, "5") and not score.match("unknown", "5")


def test_score_sign():
    assert not score.match("864", "-864")
    assert score.match("864", "-864", lenient=True)
    assert score.match("(12)", "-12")


def test_chunks_cover_document_with_overlap():
    doc = "".join(chr(97 + i % 26) for i in range(10_000))
    parts = pilot.chunks(doc)
    assert all(len(p) <= pilot.CHUNK for p in parts)
    assert parts[0][-pilot.OVERLAP:] == parts[1][:pilot.OVERLAP]
    assert doc.endswith(parts[-1])


def test_bm25_finds_the_passage_with_the_query_terms():
    parts = ["the weather was mild", "capital expenditures were 3200 in 2007", "employees and properties"] * 3
    top = pilot.bm25_top(parts, "what were capital expenditures in 2007?", k=3)
    assert top == [1, 4, 7]


def test_mcnemar_exact():
    import numpy as np
    a, b = np.array([0, 0, 0, 0, 1, 1]), np.array([1, 1, 1, 1, 1, 0])
    assert pilot.mcnemar_exact(a, b)[:2] == (4, 1)
    assert abs(pilot.mcnemar_exact(a, b)[2] - 0.375) < 1e-9
