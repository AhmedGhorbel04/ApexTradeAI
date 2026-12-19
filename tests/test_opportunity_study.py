import tempfile
import unittest
from pathlib import Path

import numpy as np

from apex.archive import HOUR
from apex.market import PAIRS,symbol
from apex.opportunity_study import (END,FIRST,EXTRA,METHODS,WINDOWS,archive,decision,
                                    opportunities,probability,spec,split)
from apex.storage import Storage,Policy


class OpportunityStudyTests(unittest.TestCase):
    def test_horizons(self):
        for h in (3,12):
            train,test = split(h)
            self.assertLess(train[-1]+h+2,40*24)
            self.assertEqual(test[0],FIRST)
            self.assertTrue((np.diff(test)==h).all())
            self.assertLess(test[-1]+h+2,END)
        self.assertEqual(len(METHODS)*len(WINDOWS)*len(PAIRS)*2,88)
        with self.assertRaises(ValueError):
            decision({"X1":dict(source="a"),"X2":dict(source="a")})

    def test_no_test_label_feedback(self):
        rng = np.random.default_rng(5)
        opens = np.exp(rng.normal(0,.02,END))
        features = (rng.normal(size=(END-48,16)),np.array(["bull","bear"]*((END-48)//2)))
        for name in ("logistic","without_relative","adaptive"):
            base = {"logistic":np.full(len(split(3)[1]),.6),"histogram":np.full(len(split(3)[1]),.3)}
            cfg = spec(PAIRS[0],3,name)
            targets,score = probability(features,opens,cfg,base)
            later = opens.copy()
            later[40*24:] *= np.linspace(.5,1.5,END-40*24)
            after,check = probability(features,later,cfg,base)
            self.assertEqual(targets,after)
            self.assertEqual(score["forecasts"],check["forecasts"])
            self.assertEqual(score["weights"],check["weights"])

    def test_hurdles_and_no_permission(self):
        prices = [(0,100.) for _ in range(END)]
        prices[FIRST+2+3] = (0,100.5)
        out = opportunities(prices,3)
        self.assertEqual((out["positive"],out["base"],out["stress"]),(1,1,0))
        for name in EXTRA:
            with self.assertRaises(ValueError):
                symbol(name[:-4]+"/USDT")

    def test_missing_data_does_not_trigger_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Storage(Path(tmp),Policy(reserve_mib=1))
            with self.assertRaises(ValueError):
                archive(s,"X1")
