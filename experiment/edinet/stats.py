"""Metrics and significance tests for comparing two scorers on the same documents.

auc                 ROC-AUC = P(score of a random fraud doc > score of a random non-fraud doc), ties count 1/2.
                    Same value as sklearn.metrics.roc_auc_score, which the EDINET-Bench code uses.
stratified_auc      the same, but only pairs inside one stratum (e.g. fiscal year) are compared. Removes what a
                    scorer gains just from knowing the stratum.
delong_paired       DeLong et al. (1988) test for two correlated AUCs. Assumes documents are independent.
cluster_boot        paired bootstrap that resamples companies, not documents. Fraud companies contribute several
                    years each, so documents are not independent and this is the primary test.
power_sim           how large an AUC gain is detectable with a given test-set shape.
"""
import numpy as np
from scipy import stats as sps


def auc(y, s):
    y = np.asarray(y).astype(int)
    s = np.asarray(s, dtype=float)
    r = sps.rankdata(s)
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def stratified_auc(y, s, strata):
    """Pair-weighted mean of within-stratum AUCs."""
    y, s, strata = np.asarray(y).astype(int), np.asarray(s, dtype=float), np.asarray(strata)
    num = den = 0.0
    for g in np.unique(strata):
        m = strata == g
        n1 = y[m].sum()
        n0 = m.sum() - n1
        if n1 and n0:
            num += auc(y[m], s[m]) * n1 * n0
            den += n1 * n0
    return num / den if den else float("nan")


def mcc(y, pred):
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    tp = ((y == 1) & (pred == 1)).sum()
    tn = ((y == 0) & (pred == 0)).sum()
    fp = ((y == 0) & (pred == 1)).sum()
    fn = ((y == 1) & (pred == 0)).sum()
    d = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return float((tp * tn - fp * fn) / d) if d else 0.0


def _placements(y, s):
    """DeLong structural components V10 (per positive) and V01 (per negative)."""
    pos, neg = s[y == 1], s[y == 0]
    psi = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    return psi.mean(axis=1), psi.mean(axis=0)


def delong_paired(y, s1, s2):
    """Returns (auc1, auc2, diff = auc2 - auc1, se, z, two-sided p)."""
    y = np.asarray(y).astype(int)
    s1, s2 = np.asarray(s1, dtype=float), np.asarray(s2, dtype=float)
    v10a, v01a = _placements(y, s1)
    v10b, v01b = _placements(y, s2)
    a1, a2 = v10a.mean(), v10b.mean()
    s10 = np.cov(np.vstack([v10a, v10b]))
    s01 = np.cov(np.vstack([v01a, v01b]))
    var = (s10[0, 0] + s10[1, 1] - 2 * s10[0, 1]) / len(v10a) + (s01[0, 0] + s01[1, 1] - 2 * s01[0, 1]) / len(v01a)
    se = float(np.sqrt(max(var, 0)))
    z = (a2 - a1) / se if se > 0 else 0.0
    return float(a1), float(a2), float(a2 - a1), se, float(z), float(2 * sps.norm.sf(abs(z)))


def cluster_boot(y, s1, s2=None, groups=None, B=5000, seed=0):
    """Company-clustered bootstrap. With s2: paired, returns dict for diff = auc(s2) - auc(s1).
    Without s2: CI for auc(s1). Resamples whole companies with replacement, separately within each class
    (a company's documents all share one label in this dataset), so class sizes stay comparable."""
    y = np.asarray(y).astype(int)
    s1 = np.asarray(s1, dtype=float)
    s2 = None if s2 is None else np.asarray(s2, dtype=float)
    groups = np.arange(len(y)) if groups is None else np.asarray(groups)
    rng = np.random.default_rng(seed)
    idx_by = {}
    for i, g in enumerate(groups):
        idx_by.setdefault(g, []).append(i)
    g_pos = [g for g, ix in idx_by.items() if y[ix[0]] == 1]
    g_neg = [g for g, ix in idx_by.items() if y[ix[0]] == 0]
    out = []
    for _ in range(B):
        pick = [g_pos[i] for i in rng.choice(len(g_pos), len(g_pos))]
        pick += [g_neg[i] for i in rng.choice(len(g_neg), len(g_neg))]
        ix = np.concatenate([idx_by[g] for g in pick])
        a1 = auc(y[ix], s1[ix])
        out.append(a1 if s2 is None else auc(y[ix], s2[ix]) - a1)
    out = np.array(out)
    lo, hi = np.percentile(out, [2.5, 97.5])
    res = {"lo": float(lo), "hi": float(hi), "se": float(out.std(ddof=1))}
    if s2 is None:
        res["auc"] = auc(y, s1)
    else:
        res["auc1"], res["auc2"] = auc(y, s1), auc(y, s2)
        res["diff"] = res["auc2"] - res["auc1"]
        # two-sided bootstrap p: how often the resampled difference falls on the other side of zero
        res["p"] = float(min(1.0, 2 * min((out <= 0).mean(), (out >= 0).mean())))
    return res


def power_sim(auc_base, delta, rho, n_neg=102, pos_cluster_sizes=None, icc=0.5, alpha=0.05, sims=400, B=400,
              seed=0):
    """Share of simulated test sets in which the clustered paired bootstrap finds auc2 > auc1 at two-sided alpha.

    Binormal scores. rho = correlation between the two scorers' noise on the same document. icc = share of a
    fraud company's score noise that is common to all of its documents (0 = documents independent).
    pos_cluster_sizes = number of fraud documents per fraud company.
    """
    rng = np.random.default_rng(seed)
    sizes = np.asarray(pos_cluster_sizes if pos_cluster_sizes is not None else [1] * 122)
    n_pos = int(sizes.sum())
    grp = np.concatenate([np.repeat(np.arange(len(sizes)), sizes), len(sizes) + np.arange(n_neg)])
    y = np.concatenate([np.ones(n_pos, int), np.zeros(n_neg, int)])
    d1 = np.sqrt(2) * sps.norm.ppf(auc_base)
    d2 = np.sqrt(2) * sps.norm.ppf(auc_base + delta)
    cov = np.array([[1, rho], [rho, 1]])
    L = np.linalg.cholesky(cov)
    hits = 0
    for k in range(sims):
        e_doc = rng.standard_normal((n_pos + n_neg, 2)) @ L.T
        e_cl = (rng.standard_normal((len(sizes), 2)) @ L.T)[grp[:n_pos]]
        e = e_doc.copy()
        e[:n_pos] = np.sqrt(1 - icc) * e_doc[:n_pos] + np.sqrt(icc) * e_cl
        s1 = e[:, 0] + d1 * y
        s2 = e[:, 1] + d2 * y
        r = cluster_boot(y, s1, s2, grp, B=B, seed=int(rng.integers(1 << 30)))
        hits += r["lo"] > 0
    return hits / sims
