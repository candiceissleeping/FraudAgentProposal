"""Scoring a predicted number against a DocFinQA gold answer.

The gold answers are strings such as "127.40", "-864", "17%", "-41.8%". This scorer is OUR OWN rule (the paper's
scoring script was not located), applied identically to every condition:
  - both sides are parsed to a number; "%" is noted; "(12)" means -12; "$" and thousands separators are dropped;
  - a prediction is right if it is within the rounding of the gold answer (half a unit of its last shown decimal)
    or within 1% of it, whichever is larger;
  - percent/fraction scale is forgiven (0.17 == 17%), because the gold answers themselves mix both forms;
  - `strict` needs the sign to agree; `lenient` also accepts the opposite sign (FinQA-style gold answers are not
    consistent about the sign of a "decrease").
"""
import re

_NUM = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")


def parse(s):
    """-> (value, n_decimals) or None."""
    if s is None:
        return None
    s = str(s).strip().replace(",", "").replace("$", "").replace("−", "-")
    neg = s.startswith("(") and s.endswith(")")
    m = _NUM.search(s)
    if not m:
        return None
    tok = m.group(0)
    try:
        v = float(tok)
    except ValueError:
        return None
    dec = len(tok.split(".")[1]) if "." in tok and "e" not in tok.lower() else 0
    return (-abs(v) if neg else v), dec


def match(pred, gold, lenient=False):
    g, p = parse(gold), parse(pred)
    if g is None or p is None:
        return False
    (gv, gd), (pv, _) = g, p
    tol = max(0.5 * 10 ** (-gd) * 1.0001, 0.01 * abs(gv))
    cands = [pv, pv * 100, pv / 100]
    if lenient:
        cands += [-c for c in cands]
    return any(abs(c - gv) <= tol for c in cands)
