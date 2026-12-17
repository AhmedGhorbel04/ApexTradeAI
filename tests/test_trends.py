import json
import tempfile
import unittest
from pathlib import Path

from apex.history import History
from apex.market import DAY,MINUTE,PAIRS
from apex.storage import Storage,Policy
from apex.trends import monitor, project, score, signal

T = 21000*DAY+807*MINUTE


def bar(i):
    price = 100+i*i*0.00002
    return T+(i-807)*MINUTE,price,price,price,price,10000


class TrendTests(unittest.TestCase):
    def test_causal_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            h = History(store)
            try:
                rows = {bar(i)[0]:bar(i) for i in range(810)}
                for p in PAIRS:
                    h.write(p,T//DAY,rows)
                forecast = project(h,T)
                sample = forecast[PAIRS[0]]
                self.assertEqual(sample["consensus"],1)
                self.assertEqual(sample["frames"]["15"]["end"],T-12*MINUTE)
                self.assertEqual(sample["frames"]["5"]["end"],T-2*MINUTE)
                rows[T] = (T,1,2,1,2,7000)
                h.write(PAIRS[0],T//DAY,rows)
                self.assertEqual(project(h,T),forecast)
            finally:
                h.db.close()
            (store.data/"status.json").write_text(json.dumps(dict(complete=True,cutoff_ms=T)))
            first = monitor(store,lambda:T/1000+10)
            self.assertEqual(first,monitor(store,lambda:T/1000+60))
            self.assertIsNone(monitor(store,lambda:T/1000+100))
            self.assertEqual(first["recent"][PAIRS[1]]["settled"],0)

    def test_missing_frame(self):
        with self.assertRaises(ValueError):
            signal([bar(i) for i in range(48)],[],1,T)

    def test_uncertain_abstains_even_with_breakout(self):
        rows = []
        for i in range(758,807):
            price = 100+i*i*0.000001
            rows.append((bar(i)[0],price,price,price,price,10000))
        frame = signal(rows,rows,1,T)
        self.assertEqual(frame["regime"],"uncertain")
        self.assertEqual(frame["breakout"],1)
        self.assertEqual(frame["direction"],0)

    def test_settlement_and_censoring(self):
        point = dict(cutoff=T,observed_ms=T+10000,consensus=1,
                     frames={k:dict(direction=-1) for k in ("1","5","15")})
        points = [point,dict(point,observed_ms=T+15000)]
        data = {T+i*MINUTE:(T+i*MINUTE,100,100,90,90,1) for i in range(1,61)}
        end = T+61*MINUTE
        self.assertEqual(score(points,data,end-1)["settled"],0)
        result = score(points,data,end)
        self.assertEqual(result["settled"],1)
        self.assertEqual(result["methods"]["consensus"]["false_positive_rate"],1)
        self.assertEqual(result["methods"]["1"]["false_discovery_rate"],0)
        del data[T+20*MINUTE]
        self.assertEqual(score(points,data,end)["missing"],1)
