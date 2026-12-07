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


def test_finlongdocqa_pages_and_tolerance():
    from experiment.finlongdocqa import pilot as fl
    doc = fl.normalise("\n---\n\n# Page 1\n\nalpha    beta\n\n---\n\n# Page 2\n\n| a | b |\n|------|------|\n| 1 | 2 |\n")
    pg = fl.pages(doc)
    assert [n for n, _ in pg] == [1, 2]
    assert "alpha beta" in pg[0][1] and "|---|---|" in pg[1][1]
    assert fl.tol_match("12.814", 12.81) and fl.tol_match("0.021", 0.02)      # rounded to two decimals first
    assert not fl.tol_match("12.9", 12.81) and not fl.tol_match(None, 1.0)
    assert fl.stratum(2).startswith("near") and fl.stratum(41).startswith("far") and fl.stratum(40).startswith("middle")


def test_crossdoc_rounding_rule_and_scoring():
    from experiment.crossdoc import build, pilot as cp
    assert build.unit(8_179_000_000) == 1_000_000 and build.unit(8_178_559_000) == 1_000 and build.unit(1_412_400_000) == 100_000
    assert not build.really_differs(8_178_559_000, 8_179_000_000)      # thousands one year, millions the next
    assert build.really_differs(1_826_000_000, 1_127_000_000)
    assert build.printed(352_583_000_000, {"352583"}) and build.printed(1_965_600_000, {"1965.6"})
    assert not build.printed(5_000_000, {"5"})                          # too few digits to count as a match
    q = {"family": "peer", "gold": {"ticker": "ABC", "ratio": 40.8}}
    assert cp.score(q, {"ticker": "abc", "answer": "40.80"})["correct"] == 1
    assert cp.score(q, {"ticker": "XYZ", "answer": 40.8})["correct"] == 0
    r = {"family": "restate", "gold": {"differing": {"K": -424.0}, "same": ["A", "B"]}}
    assert cp.score(r, {"differing": [{"ticker": "K", "difference_millions": -424}]})["correct"] == 1
    assert cp.score(r, {"differing": []})["correct"] == 0
    assert cp.score(r, {"differing": [{"ticker": "K", "difference_millions": -400}]}) == \
        {"correct": 0, "set_right": 1, "per_company_accuracy": 1.0}


def test_fraudus_prob_and_pair_boot():
    import numpy as np
    import pandas as pd
    from experiment.fraudus import pilot
    assert pilot.prob({"prob": "0.35"}) == 0.35 and pilot.prob({"prob": 1.4}) is None and pilot.prob(None) is None
    df = pd.DataFrame({"pair": [1, 1, 2, 2, 3, 3], "label": [1, 0, 1, 0, 1, 0],
                       "a": [0.9, 0.1, 0.8, 0.2, 0.7, 0.3], "b": [0.1, 0.9, 0.2, 0.8, 0.3, 0.7]})
    assert pilot.pair_boot(df, "a", B=200) == (1.0, 1.0)
    lo, hi = pilot.pair_boot(df, "a", "b", B=200)
    assert lo == hi == -1.0


def test_edgar_parsing_keeps_tables_and_exhibit_13():
    from experiment.fraudus import edgar
    raw = ("<DOCUMENT>\n<TYPE>10-K\n<TEXT>\n<html><body><p>Item 8.</p><table><tr><td>Total assets</td><td>$</td>"
           "<td>1,234</td><td>)</td></tr><tr><td>Revenue</td><td>5,678</td></tr></table></body></html>\n</TEXT>\n"
           "</DOCUMENT>\n<DOCUMENT>\n<TYPE>EX-13\n<TEXT>\n<PAGE>\n<TABLE>\nNet income      100     90\n</TABLE>\n"
           "</TEXT>\n</DOCUMENT>\n<DOCUMENT>\n<TYPE>EX-27\n<TEXT>\nskip me\n</TEXT>\n</DOCUMENT>\n"
           "<DOCUMENT>\n<TYPE>GRAPHIC\n<TEXT>\nbegin 644 a.jpg\nM123\n</TEXT>\n</DOCUMENT>")
    docs = edgar.documents(raw)
    assert [t for t, _ in docs] == ["10-K", "EX-13"]
    assert "Total assets | $1,234)" in docs[0][1] and "Revenue | 5,678" in docs[0][1]
    assert "Net income      100     90" in docs[1][1] and "<TABLE>" not in docs[1][1]
    text = edgar.report_text(raw, 2003)
    assert "(EXHIBIT 13)" in text and "skip me" not in text
    meta = {1: {"annual": [{"form": "10-K/A", "date": "2004-06-01", "period": "2003-12-31", "acc": "b"},
                           {"form": "10-K", "date": "2004-03-01", "period": "2003-12-31", "acc": "a"}]}}
    assert edgar.original_filing(meta, 1, 2003)["acc"] == "a" and edgar.original_filing(meta, 1, 2001) is None
