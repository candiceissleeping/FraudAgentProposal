import json
import unittest

import numpy as np
from sklearn.metrics import matthews_corrcoef, roc_auc_score

from experiment.edinet import llm, stats


class StatsTest(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.y = np.array([0] * 60 + [1] * 40)
        self.s1 = rng.normal(size=100) + 0.6 * self.y
        self.s2 = 0.7 * self.s1 + 0.3 * rng.normal(size=100) + 0.5 * self.y

    def test_auc_matches_sklearn_including_ties(self):
        s = np.round(self.s1, 1)
        self.assertAlmostEqual(stats.auc(self.y, s), roc_auc_score(self.y, s), places=12)

    def test_mcc_matches_sklearn(self):
        pred = (self.s1 > 0.3).astype(int)
        self.assertAlmostEqual(stats.mcc(self.y, pred), matthews_corrcoef(self.y, pred), places=12)

    def test_stratified_auc_ignores_between_stratum_shift(self):
        strata = np.array([0, 1] * 50)
        shifted = self.s1 + 100 * strata
        self.assertAlmostEqual(stats.stratified_auc(self.y, shifted, strata),
                               stats.stratified_auc(self.y, self.s1, strata), places=12)

    def test_delong_identical_scores_give_zero_difference(self):
        a1, a2, diff, se, z, p = stats.delong_paired(self.y, self.s1, self.s1)
        self.assertEqual(diff, 0.0)
        self.assertAlmostEqual(a1, roc_auc_score(self.y, self.s1), places=12)

    def test_delong_detects_clear_gain(self):
        a1, a2, diff, se, z, p = stats.delong_paired(self.y, self.s1, self.s1 + 3 * self.y)
        self.assertGreater(diff, 0.2)
        self.assertLess(p, 0.001)

    def test_cluster_boot_wider_when_documents_share_company(self):
        groups_ind = np.arange(100)
        groups_cl = np.concatenate([np.arange(60), 60 + np.repeat(np.arange(8), 5)])
        s = self.s1.copy()
        s[60:] = np.repeat(self.s1[60:68], 5)  # documents of one company score alike
        w_ind = stats.cluster_boot(self.y, s, groups=groups_ind, B=500)
        w_cl = stats.cluster_boot(self.y, s, groups=groups_cl, B=500)
        self.assertGreater(w_cl["hi"] - w_cl["lo"], w_ind["hi"] - w_ind["lo"])

    def test_paired_boot_reports_difference(self):
        r = stats.cluster_boot(self.y, self.s1, self.s1 + 3 * self.y, np.arange(100), B=300)
        self.assertGreater(r["lo"], 0)
        self.assertLess(r["p"], 0.05)


class LlmTest(unittest.TestCase):
    def test_extract_json_block(self):
        out = 'text\n```json\n{"reasoning": "x", "prob": 0.3, "prediction": 0}\n```'
        self.assertEqual(llm.extract_json(out)["prob"], 0.3)

    def test_extract_json_unparseable(self):
        self.assertIsNone(llm.extract_json("no json here"))

    def _events(self, tools, blocks=(), web=0, turns=1):
        content = [{"type": "text", "text": "ok"}] + [{"type": b} for b in blocks]
        return [{"type": "system", "subtype": "init", "tools": tools, "mcp_servers": []},
                {"type": "assistant", "message": {"model": "m", "content": content}},
                {"type": "result", "subtype": "success", "is_error": False, "num_turns": turns, "result": "ok",
                 "usage": {"server_tool_use": {"web_search_requests": web, "web_fetch_requests": 0}},
                 "modelUsage": {"m": {"webSearchRequests": web}}, "subagent_stats": {"spawned": 0}}]

    def test_verify_passes_only_for_tool_free_single_turn(self):
        self.assertTrue(llm.verify(self._events([]))["all_pass"])
        self.assertFalse(llm.verify(self._events(["WebSearch"]))["all_pass"])
        self.assertFalse(llm.verify(self._events([], blocks=["tool_use"]))["all_pass"])
        self.assertFalse(llm.verify(self._events([], web=1))["all_pass"])
        self.assertFalse(llm.verify(self._events([], turns=2))["all_pass"])
        self.assertFalse(llm.verify([])["all_pass"])  # missing evidence fails

    def test_audit_web_collects_queries_and_results(self):
        ev = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebSearch",
                                                              "input": {"query": "会社 訂正"}}]}},
              {"type": "user", "message": {"content": [{"type": "tool_result", "content": "第三者委員会"}]}}]
        q, r = llm.audit_web(ev)
        self.assertEqual(q, ["会社 訂正"])
        self.assertEqual(r, ["第三者委員会"])


class NumericTest(unittest.TestCase):
    def test_beneish_components_on_handmade_row(self):
        from experiment.edinet import numeric
        tab = lambda d: json.dumps({k: {"Prior1Year": str(p), "CurrentYear": str(c)} for k, (p, c) in d.items()})
        row = {"summary": tab({"従業員数": (100, 110)}),
               "bs": tab({"売掛金": (100, 200), "流動資産": (500, 600), "有形固定資産": (300, 300), "総資産": (1000, 1200),
                          "流動負債": (200, 300), "負債": (400, 600), "純資産": (600, 600), "現金及び預金": (100, 100)}),
               "pl": tab({"売上高": (1000, 1100), "売上原価": (600, 700), "売上総利益又は売上総損失（△)": (400, 400),
                          "販売費及び一般管理費": (200, 220), "親会社株主に帰属する当期純利益": (50, 80)}),
               "cf": tab({"営業キャッシュフロー": (60, 20), "減価償却費及び償却費": (30, 30)})}
        f = numeric.features(row)
        self.assertAlmostEqual(f["SGI"], 1.1)
        self.assertAlmostEqual(f["DSRI"], (200 / 1100) / (100 / 1000))
        self.assertAlmostEqual(f["GMI"], (400 / 1000) / (400 / 1100))
        self.assertAlmostEqual(f["TATA"], (80 - 20) / 1200)
        self.assertAlmostEqual(f["LVGI"], (300 / 1200) / (200 / 1000))


if __name__ == "__main__":
    unittest.main()
