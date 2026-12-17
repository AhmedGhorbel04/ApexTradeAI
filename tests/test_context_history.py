import json
import tempfile
import unittest
from pathlib import Path

from apex.context_history import as_of, capture, clean
from apex.history import History
from apex.market import DAY, MINUTE, PAIRS
from apex.storage import Policy, Storage
from apex.universe import as_of as screen


class ContextHistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.storage = Storage(Path(tmp.name),Policy(reserve_mib=1))
        self.history = History(self.storage)
        self.addCleanup(self.history.db.close)
        self.path = self.storage.data/"context.json"
        self.t = 20000*DAY-2500
        self.book = dict(observed=self.t-500,spread_bps=1,depth_usdt=25000,imbalance=-0.5)
        self.event = dict(observed=self.t-250,published=self.t-10000,category="monetary",tone=-1,
                          source="Federal Reserve",primary=True)
        self.sample = dict(attempted=self.t-1000,summary=dict(observed=self.t,events=1,book_count=1,
                           errors={PAIRS[1]:"Timeout","regulatory":"Timeout"}),
                           events={"a"*64:self.event},books={PAIRS[0]:self.book})

    def save(self):
        self.path.write_text(json.dumps(self.sample))
        return capture(self.storage,self.t+100)

    def test_completed_snapshot_only(self):
        self.assertEqual(self.save(),self.t)
        self.assertEqual(self.save(),self.t)
        self.assertIsNone(as_of(self.history,self.t-1))
        point = as_of(self.history,self.t+5000)
        self.assertEqual(point["news"]["monetary"]["tone"],-1)
        self.assertIsNone(point["news"]["regulatory"])
        self.assertNotIn(PAIRS[1],point["books"])
        self.assertIsNone(screen(self.history,self.t+5000))
        self.assertFalse(as_of(self.history,self.t+15*MINUTE)["books"])
        self.assertIsNone(as_of(self.history,self.t+15*MINUTE+1))
        self.book["depth_usdt"] = 99000
        with self.assertRaises(ValueError):
            self.save()
        self.assertEqual(as_of(self.history,self.t)["books"][PAIRS[0]]["depth_usdt"],25000)

    def test_bad_data(self):
        with self.assertRaises(ValueError):
            clean(self.sample,self.t-1)
        for obj,key,value in [(self.event,"observed",self.t+1),(self.book,"imbalance",1.1),
                              (self.book,"spread_bps",float("nan")),(self.event,"tone",True)]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                original = obj[key]
                obj[key] = value
                self.save()
            obj[key] = original
        self.assertIsNone(as_of(self.history,self.t))
