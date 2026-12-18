import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from apex.archive import MODEL_START, digest
from apex.catalog import inventory
from apex.distributions import (HURDLE, SPLIT, compare, contrast, evaluate, index,
                                reconstruct, run, score)
from apex.history import History
from apex.market import PAIRS
from apex.research_queue import compute, folder, register
from apex.forecast import save
from apex.spreadstudy import variance_scores
from apex.storage import Policy, Storage


class DistributionTests(unittest.TestCase):
    def test_empirical_score_against_pairwise_formula(self):
        a = np.array([0.01, -0.1, HURDLE, 0.01, 0])
        result = score(a, HURDLE)
        direct = np.mean(abs(a-HURDLE))-0.5*np.mean(abs(a[:,None]-a))
        self.assertAlmostEqual(result["crps"], direct)
        self.assertAlmostEqual(result["brier"], 0.16)
        self.assertEqual(result["lower_mean"], -0.1)
        self.assertTrue(result["covered"])
        self.assertEqual(score(np.zeros(3), 0)["crps"], 0)
        with self.assertRaises(ValueError):
            score(np.array([np.nan]), 0)

    def test_future_shock_does_not_change_forecast(self):
        values = np.exp(np.random.default_rng(17).normal(0, 0.01, 320).cumsum())
        split = 180
        def build():
            return evaluate(*reconstruct(values, split, variance_scores(values, split)))
        before = build()
        self.assertEqual(before["training"], 21)
        values[split+1:] *= 1.2
        after = build()
        self.assertNotEqual(before["rows"][0]["change"], after["rows"][0]["change"])
        for name in ("fixed", "scaled"):
            for key in ("expected", "q05", "q50", "q95", "lower_mean", "p_clear"):
                self.assertEqual(before["rows"][0][name][key], after["rows"][0][name][key])
        self.assertEqual(before["rows"][1]["fixed"]["q95"], after["rows"][1]["fixed"]["q95"])
        self.assertNotEqual(before["rows"][1]["scaled"]["q95"], after["rows"][1]["scaled"]["q95"])
        with self.assertRaisesRegex(ValueError, "P1 loss"):
            reconstruct(values, split, dict(variance_scores(values, split), rolling=0))
        with self.assertRaises(ValueError):
            reconstruct(np.ones(300), split, {})

    def test_paired_resampling_and_sensitivity(self):
        self.assertEqual(contrast(np.zeros(50))["p"], 1)
        gain = contrast(np.ones(50))
        self.assertEqual(gain["p"], 1/2001)
        self.assertEqual(gain["blocks"]["28"]["interval"], [1,1])
        diffs = np.r_[np.ones(38), -9, 100]
        result = contrast(diffs)
        self.assertEqual(result, contrast(diffs))
        self.assertAlmostEqual(result["drop_one"], 29/39)
        self.assertEqual(result["drop_5pct"], 1)
        self.assertEqual(result["p"], max(b["p"] for b in result["blocks"].values()))
        with self.assertRaises(ValueError):
            contrast(np.ones(27))

    def test_seal_preflight_and_recovery(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        store = Storage(Path(tmp.name), Policy(reserve_mib=1))
        history = History(store)
        self.addCleanup(history.db.close)
        values = np.exp(np.random.default_rng(9).normal(0, 0.01, 260*24).cumsum())
        rows = [(0,0,0,0,float(v)) for v in values]
        original = dict(source=digest([rows,rows]), approved=False,
                        variance={p:variance_scores(values,SPLIT) for p in PAIRS})
        with self.assertRaisesRegex(ValueError, "Missing P1"):
            compute(history,"S1",0)
        folder(store).mkdir(parents=True)
        save(folder(store)/"P1.json", dict(key="P1", result=original))
        with patch("apex.distributions.read",return_value=rows) as source:
            with self.assertRaisesRegex(ValueError,"Changed P1"):
                run(history,dict(original,source="0"*64))
            source.reset_mock()
            result = compute(history,"S1",0)
            self.assertEqual([c.args for c in source.call_args_list],
                             [(history,p,0,260,MODEL_START) for p in PAIRS])
            self.assertFalse(result["approved"])
            self.assertEqual(len(result["series"][PAIRS[0]]["rows"]),319)
            self.assertEqual(len(result["comparisons"]),6)
            self.assertEqual(result["comparisons"],compare(result["series"]))
            register(store,"S1",result)
            index(store,result)
            self.assertEqual(inventory(store),{"S1":2})
            source.reset_mock()
            with self.assertRaisesRegex(ValueError, "Already recorded"):
                run(history,original)
            source.assert_not_called()
            with self.assertRaisesRegex(ValueError, "conflict"):
                index(store,dict(result,parent="x"))
