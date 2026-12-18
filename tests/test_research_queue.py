import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.forecast import read,save
from apex.market import MINUTE,PAIRS,DAY
from apex.research_queue import BLOCKS,KEYS,compute,folder,order,tick
from apex.rotation import cross_section,weekly,books
from apex.storage import Policy,Storage
from scripts import research_worker


class ResearchQueueTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name),Policy(reserve_mib=1))
        self.root = folder(self.store)
        memory = patch("apex.research_queue.available",return_value=2**31)
        memory.start()
        self.addCleanup(memory.stop)

    def test_disallow_execution_and_future(self):
        with self.assertRaises(ValueError):
            compute(None,"arbitrary",0)
        with self.assertRaises(ValueError):
            weekly(None,0,BLOCKS["M2-1"]-1)
        self.assertNotIn("O1",order(0,["M1"],{}))
        self.assertEqual(order(BLOCKS["M2-1"],KEYS[:5],{}),["M2-1"])
        with patch("apex.research_queue.main",return_value="waiting"),patch("os.chdir"),\
                patch("sys.path",[]),patch.dict("os.environ",{}):
            self.assertEqual(research_worker.run(),"waiting")

    def test_pause_and_retry_cap(self):
        with patch("apex.research_queue.compute",side_effect=RuntimeError("redacted")) as task:
            flag = self.store.data/"PAUSE-RESEARCH"
            flag.touch()
            self.assertEqual(tick(self.store,0),"paused")
            flag.unlink()
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    tick(self.store,0)
            state = read(self.root/"state.json")
            self.assertEqual(task.call_count,2)
            self.assertEqual(state["errors"],{"Q1":"RuntimeError"})
            self.assertNotIn("Q1",order(0,[],state["attempts"]))

    def test_recovery_and_missing_evidence(self):
        with patch("apex.research_queue.compute",return_value={"approved":False}) as fn:
            self.assertEqual(tick(self.store,0),"Q1")
            path = self.root/"state.json"
            state = read(path)
            state.update(completed=[],running="Q1",errors={"Q1":"Interrupted"})
            save(path,state)
            self.assertEqual(tick(self.store,0),"M1")
            self.assertEqual(read(path)["errors"],{})
            (self.root/"M1.json").unlink()
            with self.assertRaises(ValueError):
                tick(self.store,0)
            self.assertEqual(fn.call_count,2)

    def test_change_exit_only(self):
        def point(k):
            return dict(universe={str(i):dict(price=100+k*i,spread=2) for i in range(12)})
        args = point(0),point(1),point(2)
        missing = cross_section(*args,None)
        complete = cross_section(*args,point(3))
        self.assertEqual(missing["leaders"],complete["leaders"])
        self.assertEqual(complete["selected"]["wins"],2)
        self.assertEqual(missing["selected"]["bounded_hits"],0)
        self.assertEqual(missing["rest"]["bounded_hits"],10)
        self.assertIsNone(cross_section(None,*args))

    def test_book_lag_and_missing(self):
        from apex.history import History
        history = History(self.store)
        self.addCleanup(history.db.close)
        bars = {i*MINUTE:(i*MINUTE,100,102,99,101,10) for i in range(1,15)}
        point = dict(books={PAIRS[0]:dict(observed=0,imbalance=0.2,spread_bps=1,depth_usdt=1000)})
        with patch.object(history,"day",return_value=bars),patch("apex.rotation.context",return_value=point):
            out = books(history,0,DAY,15*MINUTE)
            self.assertEqual(len(out["points"][PAIRS[0]]),1)
            self.assertEqual(out["expected"],96)
            self.assertTrue(out["points"][PAIRS[0]][0]["clears"])
            del bars[MINUTE]
            self.assertFalse(books(history,0,DAY,15*MINUTE)["points"][PAIRS[0]])
