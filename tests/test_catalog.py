import tempfile
import unittest
from pathlib import Path

from apex.catalog import candidate,catalog,inventory,preflight,record
from apex.market import PAIRS
from apex.storage import Policy,Storage


class CatalogTests(unittest.TestCase):
    def test_semantic_alias_before_training(self):
        from apex.challengers import checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            spec = {"p":[6,{"q":0.0}]}
            alias = {"p":[6.0,{"q":-0.0}]}
            why = "Transfer only across separate observation windows"
            checkpoint(store,"a","a"*64,spec,lambda:dict(net=-.01))
            def forbidden():
                self.fail("Attempted a repeated fit")
            for name,dataset in (("a","b"),("b","a")):
                with self.assertRaises(ValueError):
                    checkpoint(store,name,dataset*64,alias,forbidden,transfer=why)
            checkpoint(store,"b","b"*64,alias,lambda:dict(net=-.02),transfer=why)
            with catalog(store) as db:
                preflight(db,{"p":[6,{"q":False}]},"a")
                with self.assertRaises(ValueError):
                    record(db,spec,"c","b"*64,dict(net=1),why)
            self.assertEqual(inventory(store),{"a":1,"b":1})

    def test_duplicate_and_retest_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            spec = candidate(PAIRS[0],110,dict(window=6,model="hist"))
            args = spec,"one","a"*64,dict(net=-0.01)
            with catalog(store) as db:
                record(db,*args)
                record(db,*args)
            self.assertEqual(inventory(store),{"one":1})
            with catalog(store) as db:
                with self.assertRaises(ValueError):
                    record(db,spec,"one","a"*64,dict(net=1))
                reverse = candidate(PAIRS[0],110,dict(model="hist",window=6))
                for name in ("one","two"):
                    with self.assertRaises(ValueError):
                        preflight(db,reverse,name)
                record(db,reverse,"two","b"*64,dict(net=-.02),
                       "Pre-registered independent market interval with changed data")
            self.assertEqual(inventory(store),{"one":1,"two":1})
            with catalog(store) as db:
                db.execute("UPDATE trials SET result='{}'")
            with self.assertRaises(ValueError):
                inventory(store)

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            with self.assertRaises(RuntimeError),catalog(store) as db:
                record(db,candidate(PAIRS[1],120,["trend"]),"a","f"*64,dict(net=0))
                raise RuntimeError("Interrupted")
            self.assertEqual(inventory(store),{})
