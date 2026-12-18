import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.archive import HOUR
from apex.catalog import inventory
from apex.forecast import read,save
from apex.history import History
from apex.market import MINUTE
from apex.research_queue import compute,order,register
from apex.storage import Policy,Storage
from apex.weekly import GROUPS, START, WEEK, due, forecast, sample


class WeeklyTests(unittest.TestCase):
    def test_rolling_deadlines(self):
        first = START+WEEK+HOUR
        self.assertNotIn("W-1",order(first-1,[],{}))
        self.assertIn("W-1",order(first,[],{}))
        self.assertNotIn("W-1",order(first,[],{"W-1":2}))
        self.assertIn("W-53",order(first+52*WEEK,[],{}))
        self.assertEqual(due(first)["W-2"],first+WEEK)
        with self.assertRaises(ValueError):
            compute(None,"W-1",first-1)

    def test_coverage_skip_is_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Storage(Path(tmp),Policy(reserve_mib=1))
            h = History(s)
            self.addCleanup(h.db.close)
            first = START+WEEK+HOUR
            with patch("apex.weekly.as_of",return_value=None) as fetch:
                result = compute(h,"W-1",first)
                self.assertEqual(result["insufficient"],"training coverage")
                self.assertFalse(result["board"])
                self.assertTrue(all(START<=call.args[1]<START+WEEK for call in fetch.call_args_list))
                path = s.data/"example.json"
                save(path,result)
                register(s,"W-1",read(path))
                register(s,"W-1",read(path))
                with self.assertRaises(ValueError):
                    compute(h,"W-1",first)
                repeat = compute(h,"W-2",first+WEEK)
                self.assertNotEqual(result["source"],repeat["source"])
                register(s,"W-2",repeat)
                self.assertEqual(inventory(s),{"W-1":1,"W-2":1})

    def test_clock_gate_and_crash_after_publication(self):
        import json
        from apex.research_queue import tick,folder
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            t = START+WEEK+HOUR
            only_week = lambda now,done,failed: [] if "W-1" in done else ["W-1"]
            with patch("apex.research_queue.order",side_effect=only_week), \
                    patch("apex.research_queue.available",return_value=2**31), \
                    patch("apex.weekly.as_of",return_value=None):
                self.assertEqual(tick(store,t),"awaiting_clock")
                (store.data/"status.json").write_text(json.dumps(dict(complete=True,cutoff_ms=t)))
                with patch("apex.weekly.register",side_effect=OSError):
                    with self.assertRaises(OSError):
                        tick(store,t)
                with patch("apex.weekly.fit",side_effect=AssertionError):
                    self.assertEqual(tick(store,t),"waiting")
                state = read(folder(store)/"state.json")
                self.assertEqual(state["attempts"],{"W-1":1})
                self.assertEqual(state["errors"],{})
                self.assertEqual(inventory(store),{"W-1":1})

    def test_frozen_priority_and_embargo(self):
        def row(day,reverse):
            out = dict(day=day)
            for g,p in zip(GROUPS,(0,1,.5) if reverse else (1,0,.5),strict=True):
                out[g] = dict(n=2,missing=0,closer=0,net=p,stress=p)
            return out
        train = [row(d,False) for d in range(4) for i in range(23)]
        a = forecast(train+[row(d,True) for d in (4,5,6) for i in range(23)])
        b = forecast(train+[row(d,False) for d in (4,5,6) for i in range(23)])
        self.assertEqual(a["model"],b["model"])
        self.assertEqual(a["model"]["first"],"leaders")
        self.assertLess(a["board"][0]["stress"]["gain"],0)
        self.assertGreater(b["board"][0]["stress"]["gain"],0)
        self.assertEqual((a["training_hours"],a["test_hours"]),(92,46))
        self.assertFalse(a["approved"])

    def test_lost_names_and_stale_entries(self):
        def point(t):
            return dict(observed_ms=t,universe={f"A{i}USDT":dict(volume=1e7,spread=5,end=t,
                price=100+i*(t-START)/HOUR) for i in range(10)})
        t = START+HOUR
        points = [point(t+k*MINUTE) for k in (-30,0,5,20)]
        del points[-1]["universe"]["A9USDT"]
        row = sample([(0,t,points)])[0]
        self.assertEqual(row["leaders"]["missing"],1)
        points[2]["observed_ms"] = t
        self.assertEqual(sample([(0,t,points)])[0]["all"]["missing"],10)
