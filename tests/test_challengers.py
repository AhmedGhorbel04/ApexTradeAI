import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from apex.archive import MODEL_START,HOUR
from apex.attribution import attribute
from apex.breadth import rank, measure, summarize, run, STEP
from apex.challengers import (GROUPS, HORIZONS, ORIGIN, checkpoint, design, indices,
                              passed, predict, table, decision, audit)
from apex.forward import START
from apex.market import PAIRS,DAY
from apex.research_queue import BREADTH, compute, order
from apex.rotation import BEGIN
from apex.storage import Storage, Policy


class ChallengerTests(unittest.TestCase):
    def test_attribution_partition(self):
        def row(width,change):
            return dict(change=change,fixed=dict(q05=-1,q95=1,crps=2,brier=0.25,
                        p_clear=0.5,covered=True),scaled=dict(q05=-width,q95=width,crps=width,
                        brier=0.3,p_clear=0.6,covered=abs(change)<=width))
        rows = [row(.5,.6),row(1,.2),row(1.3,-2)]
        out = attribute(rows)
        for groups in out.values():
            self.assertAlmostEqual(sum(v["crps"]["contribution"] for v in groups.values()),3.2/3)
        self.assertEqual(out["outcome"]["below"]["n"],1)
        rows[0]["scaled"]["covered"] = True
        with self.assertRaises(ValueError):
            attribute(rows)

    def test_causal_design_and_purge(self):
        self.assertLessEqual(ORIGIN+200*DAY,MODEL_START-360*DAY)
        self.assertEqual(sorted(sum(GROUPS.values(),())),list(range(16)))
        for h in HORIZONS:
            train,test = indices(110,160*24,h)
            self.assertLess(train[-1]+2+h,110*24)
            self.assertGreaterEqual(test[0],111*24)
            self.assertLess(test[-1]+2+h,160*24)
            self.assertTrue((np.diff(test)==h).all())
        rng = np.random.default_rng(15)
        x = rng.normal(size=(3840-48,16))
        opens = np.exp(rng.normal(0,0.015,size=3840))
        args = (x,np.full(len(x),"bull"))
        spec = design(PAIRS[0],110,6,"relative")
        a = predict(args,opens,spec,3840)
        x[:,15] += 3
        opens[110*24:] *= np.linspace(1,3,1200)
        b = predict(args,opens,spec,3840)
        self.assertEqual(a[0],b[0])
        self.assertEqual(a[1]["forecasts"],b[1]["forecasts"])

    def test_relative_feature_prefix(self):
        def series(n):
            return [(MODEL_START+i*HOUR,100,105,90,100+np.sin(i*n),1e4) for i in range(90)]
        a,b = series(1),series(2)
        np.testing.assert_allclose(table(a[:72],b[:72])[0],table(a,b)[0][:24])

    def test_resume_without_retraining(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            args = (store,"T2","e"*64,design(PAIRS[0],110,6,"full"))
            calculate = Mock(return_value=dict(score=1))
            self.assertEqual(checkpoint(*args,calculate),checkpoint(*args,calculate))
            self.assertEqual(calculate.call_count,1)
            next((store.root/"reports").rglob("*.json")).unlink()
            with self.assertRaisesRegex(ValueError,"Already recorded"):
                checkpoint(*args,calculate)
            calculate.assert_called_once()

    def test_stress_and_exit_veto(self):
        ok = dict(net=0.01,completed_trades=20,unresolved=False,drawdown=0.04)
        trial = dict(score=dict(brier=.2,reference=.25),benchmark=dict(base=0,stress=0),
                     runs=dict(base=ok,stress=ok))
        self.assertTrue(passed(trial,.01))
        self.assertFalse(passed(trial,.1))
        for change in (dict(net=-.01),dict(completed_trades=19),dict(unresolved=True),dict(drawdown=.06)):
            trial["runs"]["stress"] = dict(ok,**change)
            self.assertFalse(passed(trial,.01))

    def test_invalid_family_and_resolution(self):
        from apex.validation import require_resolution
        invalid = dict(net=float("nan"),completed_trades=20,unresolved=False,drawdown=.01)
        item = dict(score=dict(brier=.1,reference=.2),benchmark=dict(base=0,stress=0),
                    runs=dict(base=invalid,stress=invalid))
        self.assertFalse(passed(item,.01))
        invalid["net"] = .05
        self.assertFalse(passed(item,float("nan")))
        item.update(spec=design(PAIRS[0],110,6,"full"),drop="full",protocol="T2",source="s")
        invalid["p"] = .001
        with self.assertRaises(ValueError):
            decision([item]*90)
        with self.assertRaises(ValueError):
            audit(dict(trials=[]),dict(parent=None,trials=[]))
        with self.assertRaises(ValueError):
            require_resolution(120,2000)
        require_resolution(24,9999)

    def test_missing_exits_do_not_change_selection(self):
        def point(t):
            names = ["BTCUSDT","ETHUSDT","BADUPUSDT"]+[f"A{i}USDT" for i in range(10)]
            return dict(observed_ms=t,universe={n:dict(price=100+t*i,volume=1e7,spread=2,end=t)
                                                for i,n in enumerate(names)})
        a,b,c,d = map(point,range(1,5))
        ranking = rank(a,b)
        self.assertEqual(ranking["leaders"],["A8USDT","A9USDT"])
        del d["universe"]["A9USDT"]
        values = measure(ranking,b,c,d)
        stats = summarize([dict(ranking=ranking,outcomes=values)],"leaders")
        self.assertEqual(stats["missing"],1)
        self.assertEqual(stats["stress"]["lower_hit"],.5)
        self.assertEqual(measure(ranking,b,b,d),{})

    def test_embargo_and_future(self):
        self.assertNotIn("T3",order(0,[],{}))
        self.assertNotIn("T1",order(0,[],{}))
        with self.assertRaises(ValueError):
            compute(None,"U2-1",BREADTH["U2-1"]-1)
        with patch("apex.breadth.as_of",return_value=None) as fetch:
            result = run(Mock(),None,START+HOUR)
            self.assertEqual(result["expected"],result["missing"])
            self.assertTrue(all(c.args[1]<START for c in fetch.call_args_list))
            fetch.reset_mock()
            run(Mock(),0,BREADTH["U2-1"])
            self.assertTrue(all(c.args[1]>=BEGIN for c in fetch.call_args_list))
