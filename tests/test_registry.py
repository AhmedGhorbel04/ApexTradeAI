import tempfile
import unittest
from pathlib import Path

from apex.registry import observe, register, registry
from apex.storage import Storage, Policy


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name), Policy(reserve_mib=1))
        self.proof = dict(independent=True, all_folds=True, adjusted_p=0.01, stress_net=0.02,
                          excess=0.01, drawdown=0.02, brier_gain=0.001)

    def test_rejected(self):
        with registry(self.store) as db:
            bad = self.proof | {"independent":False}
            self.assertEqual(register(db, "bad", bad), "rejected")
            self.assertEqual(register(db, "bad", bad), "rejected")
            with self.assertRaises(ValueError):
                register(db, "bad", self.proof)
            with self.assertRaises(ValueError):
                observe(db, "bad", 1, 0, 0, 0, 0)

    def test_shadow_and_rollback(self):
        with registry(self.store) as db:
            self.assertEqual(register(db, "test", self.proof), "shadow")
            for day in range(30):
                observe(db, "test", day, 0.001, 0, 0.2, 0.25)
            self.assertEqual(db.execute("SELECT id FROM models WHERE status='champion'").fetchone()[0], "test")
        with registry(self.store) as db:
            with self.assertRaises(ValueError):
                observe(db, "test", 29, 0, 0, 0, 0)
            observe(db, "test", 30, -0.02, 0, 0.3, 0.25)
            self.assertEqual(db.execute("SELECT id FROM models WHERE status='champion'").fetchone()[0], "cash")
            self.assertEqual(db.execute("SELECT count(*) FROM transitions").fetchone()[0], 6)

    def test_invalid_numeric_evidence(self):
        with registry(self.store) as db:
            for k,v in (("brier_gain",2),("adjusted_p",False),("excess",True)):
                self.assertEqual(register(db,k,self.proof|{k:v}),"rejected")
            register(db,"test",self.proof)
            with self.assertRaises(ValueError):
                observe(db,"test",1,True,0,.1,.2)

    def test_expired_shadow_and_rollback(self):
        from apex.registry import expire
        with registry(self.store) as db:
            register(db,"test",self.proof)
            register(db,"silent",self.proof)
            db.execute("UPDATE transitions SET observed=? WHERE model='silent'",(128*86400,))
            for day in range(100,130):
                observe(db,"test",day,.001,0,.2,.25)
            self.assertEqual(expire(db,130),[])
            self.assertEqual(expire(db,131),["silent"])
            self.assertEqual(expire(db,132),["test"])
            self.assertEqual(expire(db,133),[])
            self.assertEqual(db.execute("SELECT id FROM models WHERE status='champion'").fetchone()[0],"cash")

    def test_queue_requires_exchange_clock_for_retirement(self):
        import json
        from unittest.mock import patch
        from apex.research_queue import tick
        from apex.market import DAY
        with registry(self.store) as db:
            register(db,"silent",self.proof)
            observe(db,"silent",100,0,0,.2,.25)
        with patch("apex.research_queue.order",return_value=[]), \
                patch("apex.research_queue.available",return_value=2**31):
            tick(self.store,103*DAY)
            with registry(self.store) as db:
                self.assertEqual(register(db,"silent",self.proof),"shadow")
            (self.store.data/"status.json").write_text(json.dumps(dict(complete=True,cutoff_ms=103*DAY)))
            tick(self.store,103*DAY)
            with registry(self.store) as db:
                self.assertEqual(register(db,"silent",self.proof),"retired")
