import unittest

from apex.archive import HOUR
from apex.statistics import block_risk
from apex.tailrisk import daily_scores, forecast, outcomes, path_scores, samples


class TailRiskTests(unittest.TestCase):
    def test_known_loss_and_matching(self):
        records = [("bear","high",-0.02)]*60+[("bull","normal",0.01)]*60
        scores = forecast(records,"bear","high")
        self.assertEqual(scores["all"]["p_loss"],0.5)
        self.assertEqual(scores["vol-high"]["p_loss"],1)
        self.assertEqual(scores["trend-bear"]["cvar"],0.02)
        self.assertNotIn("trend-flat",forecast(records,"flat","high"))
        # Yesterday's large loss must not affect today's forecast.
        report = daily_scores(records+[("bear","high",-0.8),("bear","high",-0.03)])
        self.assertEqual(report["vol-high"]["breaches"],1)
        self.assertEqual(report["vol-high"]["matched_baseline"],0.25)
        self.assertEqual(report["all"]["mean_cvar95"],0.02)

    def test_condition_first_block_only(self):
        changes = [-0.01]*20+[0.01]*100
        pred = block_risk(changes,paths=200,first_starts=list(range(20)))
        self.assertEqual(pred["loss_probability"][1],1)
        self.assertLess(pred["loss_probability"][30],1)
        for invalid in ([0]*20,list(range(19)),list(range(116))):
            with self.assertRaises(ValueError):
                block_risk(changes,paths=200,first_starts=invalid)

    def test_future_perturbation_and_paths(self):
        records = [("bull","normal",0.001)]*171
        original = path_scores(records,200)
        self.assertEqual(len(original),6)
        records[-1] = ("bear","high",-0.8)
        later = path_scores(records,200)
        for a,b in zip(original,later):
            self.assertEqual(a["estimate"],b["estimate"])
            self.assertFalse(a["actual"]["ruin"])
            self.assertTrue(b["actual"]["ruin"])
        self.assertTrue(outcomes([-0.6,1])["ruin"])

    def test_prefix_and_gap(self):
        data = [(i*HOUR,1,1,1,1,100000) for i in range(96)]
        before = samples(data,data)
        data[-1]=(95*HOUR,1,2,1,2,100000)
        after = samples(data,data)
        self.assertEqual(before[0][:2],after[0][:2])
        self.assertEqual(after[0][2],1)
        with self.assertRaises(ValueError):
            samples(data[1:],data[1:])
