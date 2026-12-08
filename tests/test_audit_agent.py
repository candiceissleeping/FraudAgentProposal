import unittest

from experiment.fraudus import audit_agent as aa


class TestAuditAgent(unittest.TestCase):
    def test_ratios(self):
        years = {"FY2001": {"revenue": 1000, "cost_of_sales": 600, "accounts_receivable": 100, "inventory": 60,
                            "net_income": 50, "cash_flow_from_operations": 20, "total_assets": 500},
                 "FY2002": {"revenue": 1100, "gross_profit": 400, "accounts_receivable": 200, "inventory": None,
                            "net_income": 60, "cash_flow_from_operations": 70, "total_assets": 600}}
        d = aa.ratios(years)
        self.assertAlmostEqual(d.loc["FY2001", "dso"], 36.5)
        self.assertAlmostEqual(d.loc["FY2001", "inventory_days"], 36.5)
        self.assertAlmostEqual(d.loc["FY2002", "gross_margin"], 400 / 1100)
        self.assertAlmostEqual(d.loc["FY2001", "accruals_to_assets"], 0.06)
        self.assertAlmostEqual(d.loc["FY2002", "accounts_receivable_growth"], 1.0)
        self.assertTrue(d.loc["FY2002", "inventory_days"] != d.loc["FY2002", "inventory_days"])  # NaN
        self.assertIn("dso", aa.table_text(d))

    def test_checks(self):
        h = lambda area: {"area": area, "if_true": "x", "if_false": "y"}
        ok = {"hypotheses": [h("revenue"), h("estimates"), h("unusual_transactions"), h("disclosure")],
              "risk_factors": []}
        self.assertIsNone(aa.check("S5", ok))
        no_rev = {"hypotheses": [h("other"), h("estimates"), h("unusual_transactions"), h("disclosure")],
                  "risk_factors": []}
        self.assertIn("revenue", aa.check("S5", no_rev))
        self.assertIsNone(aa.check("S5", {**no_rev, "revenue_rebuttal": "service company with cash sales"}))
        self.assertIsNotNone(aa.check("S3", {"years": {"FY2001": {"revenue": 1, "net_income": 1}}}))
        self.assertIsNone(aa.check("S8", {"prob": 0.3}))
        self.assertIsNotNone(aa.check("S8", {"prob": 1.3}))
        self.assertIsNotNone(aa.check("S6", {"assessment": "maybe", "tests_done": ["a"]}))
        self.assertIsNone(aa.check("S6", {"assessment": "neutral", "tests_done": ["a"]}))
        self.assertIsNone(aa.check("S7", {"further_hypotheses": []}))

    def test_subset_is_ten_pairs(self):
        s = aa.subset()
        self.assertEqual(s.pair.nunique(), 10)
        self.assertEqual(len(s), 20)
        self.assertEqual(int(s.label.sum()), 10)


if __name__ == "__main__":
    unittest.main()
