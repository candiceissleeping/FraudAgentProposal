"""How large an AUC gain can the 224-document test set show? (design-stage estimate, no test data read)

Test-set shape used: 102 non-fraud documents (one per company) and 122 fraud documents. The paper gives the
document counts (Table 3). That the 122 fraud documents come from 50 companies is taken from a third-party
audit of the public dataset (github.com/drag0sd0g/Ometsuke README); the split of 122 over 50 companies below
follows the TRAIN distribution of documents per fraud company.

Usage: python -m experiment.edinet.power      -> results/edinet/power.csv
"""
import itertools
import os

import pandas as pd

from . import stats

SIZES = [1] * 17 + [2] * 13 + [3] * 8 + [4] * 6 + [5] * 5 + [6] * 1  # 50 companies, 122 documents
assert len(SIZES) == 50 and sum(SIZES) == 122


def main(sims=200, B=300):
    rows = []
    for base, delta, rho, icc in itertools.product([0.73], [0.03, 0.05, 0.07, 0.10], [0.7, 0.9], [0.5, 0.8]):
        p = stats.power_sim(base, delta, rho, n_neg=102, pos_cluster_sizes=SIZES, icc=icc, sims=sims, B=B, seed=7)
        rows.append({"baseline_auc": base, "true_gain": delta, "score_correlation": rho,
                     "within_company_correlation": icc, "power": p})
        print(rows[-1], flush=True)
    os.makedirs("results/edinet", exist_ok=True)
    pd.DataFrame(rows).to_csv("results/edinet/power.csv", index=False)


if __name__ == "__main__":
    main()
