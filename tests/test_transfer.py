import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import numpy as np

from apex.archive import HOUR, digest
from apex.challengers import checkpoint, table
from apex.market import PAIRS
from apex.storage import Policy, Storage
from apex.transfer import (BLOCK, ORIGIN, STARTS, TEST, TRAIN, WINDOW, REASON, design, evaluate,
                           predict, replay, replicate, source)


class TransferTests(unittest.TestCase):
    def test_schedule(self):
        starts = list(STARTS.values())
        self.assertTrue(all(b-a>=BLOCK for a,b in zip(starts,starts[1:])))
        self.assertLess(TRAIN[-1]+8,100*24)
        self.assertEqual(TEST[0],101*24)
        self.assertLess(TEST[-1]+8,180*24)
        with self.assertRaises(ValueError):
            source(None,"V2-1",STARTS["V2-1"]+BLOCK)
        with self.assertRaises(ValueError):
            source(Mock(day=Mock(return_value={})),"V2-1",STARTS["V2-1"]+BLOCK+HOUR)
        with self.assertRaises(ValueError):
            evaluate([dict(source="a"),dict(source="a")])

    def test_selection_and_prediction_causality(self):
        rng = np.random.default_rng(1729)
        x = rng.normal(size=(4320-48,16))
        zones = np.array(["bull","bear"]*(len(x)//2))
        opens = np.exp(rng.normal(0,.02,4320))
        score = predict((x,zones),opens,"interaction")[1]
        x[TEST[25]-47:] *= 10
        opens[2400:] *= np.linspace(1,4,1920)
        other = predict((x,zones),opens,"interaction")[1]
        self.assertEqual(score["ranking"],other["ranking"])
        self.assertEqual(score["forecasts"][:26],other["forecasts"][:26])
        self.assertEqual(score["threshold"],other["threshold"])

    def test_independent_verification(self):
        rng = np.random.default_rng(203)
        def series():
            return [(ORIGIN+i*HOUR,p,p*1.01,p*.99,p,1200.) for i,p in
                    enumerate(np.exp(rng.normal(0,.01,4320))*100)]
        a,b = series(),series()
        inputs = table(a,b)
        for policy in ("interaction","relative"):
            targets,score = predict(inputs,np.array([r[1] for r in a]),policy)
            trial = dict(spec=design(PAIRS[0],policy),score=score,
                         runs=replay(a,PAIRS[0],WINDOW,"challenger",targets))
            self.assertEqual(len(replicate(a,b,trial)),2)
            score["forecasts"][0] += .01
            with self.assertRaises(ValueError):
                replicate(a,b,trial)

    def test_new_protocol_needs_new_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            spec = design(PAIRS[0],"relative")
            fit = Mock(return_value=dict(score=0))
            checkpoint(store,"V1-1",digest(1),spec,fit)
            with self.assertRaises(ValueError):
                checkpoint(store,"V1-2",digest(1),spec,fit,transfer=REASON)
            fit.assert_called_once()
            checkpoint(store,"V1-2",digest(2),spec,fit,transfer=REASON)
            self.assertEqual(fit.call_count,2)

    def test_queue_recovery_and_due_dates(self):
        from apex.research_queue import PLAN, TRANSFER, V_KEYS, order
        from apex.transfer import review
        self.assertEqual(tuple(STARTS),V_KEYS)
        self.assertEqual(order(0,list(PLAN)[:-2],{}),["V1-1"])
        for key,due in TRANSFER.items():
            self.assertEqual(due,STARTS[key]+BLOCK+HOUR)
            prior = V_KEYS[:V_KEYS.index(key)]
            self.assertNotIn(key,order(due-1,prior,{}))
            self.assertIn(key,order(due,prior,{}))
            self.assertNotIn(key,order(due,prior[:-1],{}))
        with self.assertRaises(ValueError):
            review(None,[])
