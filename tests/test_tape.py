import asyncio
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from apex.market import MINUTE
from apex.risk import Account
from apex.storage import Policy, Storage
from apex.tape import STREAMS, capture, decode, execute, load, measure, reject_redirect, summarize

T = 100000*MINUTE
CASH = Account(10000,0,10000,10000)


def event(offset=0,seq=1,mid=100,qty=1000,stream=0):
    def levels(sign):
        return [[str(mid+sign*.01*i),str(qty)] for i in range(1,21)]
    raw = dict(stream=list(STREAMS)[stream],data=dict(lastUpdateId=seq,bids=levels(-1),asks=levels(1)))
    return decode(json.dumps(raw),T+offset)


class TapeTests(unittest.TestCase):
    def test_depth(self):
        a,b = event(),event(300,2,qty=1)
        self.assertTrue(measure(b,a)["depleted"])
        self.assertAlmostEqual(measure(a)["microprice"],100)
        self.assertRaises(ValueError,measure,a,b)
        self.assertRaises(ValueError,measure,event(1600,2),a)
        self.assertRaises(ValueError,measure,a,a)
        self.assertRaises(ValueError,event,qty=float("inf"))
        self.assertRaises(ValueError,summarize,[a,b])
        both = [a,b,event(stream=1),event(100,2,stream=1)]
        self.assertEqual(summarize(both)[a["pair"]]["depleted"],1)

    def test_lag_and_expiry(self):
        books = [event(),event(100,2,100.3),event(300,3),event(400,4,99)]
        base = execute(books,CASH,True,10000,T)
        self.assertEqual((base["reason"],base["delay"]),("filled",300))
        self.assertEqual(execute(books[:-1],CASH,True,10000,T),base)
        self.assertLess(execute(books,CASH,True,10000,T,stress=2)["state"].cash,base["state"].cash)
        self.assertEqual(execute(books[:2],CASH,True,10000,T)["reason"],"expired")
        self.assertEqual(execute(books,CASH,True,10000,T,halted=True)["reason"],"halt")
        self.assertEqual(execute(books,CASH,False,10000,T)["reason"],"cash")
        self.assertRaises(ValueError,execute,books,CASH,True,10000,T-MINUTE)

    def test_recheck_and_partial(self):
        self.assertEqual(execute([event(),event(300,2,qty=1)],CASH,True,10000,T)["reason"],"depletion")
        partial = execute([event(qty=1),event(300,2,qty=1)],CASH,True,10000,T)
        self.assertEqual(partial["reason"],"partial")
        self.assertGreater(partial["cancelled"],0)
        state = partial["state"]
        self.assertAlmostEqual(state.cash+state.units*partial["price"]+partial["fee"],10000)
        closing = execute([event(MINUTE,3),event(MINUTE+250,4)],state,False,10000,T+MINUTE)
        self.assertEqual(closing["state"].units,0)
        self.assertLess(closing["state"].cash,10000)
        bad = event(300,2)
        bad["asks"].reverse()
        self.assertRaises(ValueError,execute,[event(),bad],CASH,True,10000,T)

    def test_offline_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Storage(Path(tmp),Policy(reserve_mib=1))
            (s.data/"HALT").touch()
            with self.assertRaises(InterruptedError):
                asyncio.run(capture(s))
            with self.assertRaises(ValueError):
                asyncio.run(reject_redirect())
            path = s.data/"bad.gz"
            path.write_bytes(gzip.compress(b'{"data":{},"sha256":"bad"}'))
            self.assertRaises(ValueError,load,path)

    def test_stress_at_arrival_and_price_jump(self):
        wide = event(300,2)
        wide["asks"] = [[p+.1,q] for p,q in wide["asks"]]
        self.assertEqual(execute([event(),wide],CASH,True,10000,T,stress=2)["reason"],"liquidity")
        self.assertEqual(execute([event(),event(300,2,mid=80)],CASH,True,10000,T,halted=True)["state"],CASH)
        expired = execute([event(),event(1100,2,mid=80)],CASH,True,10000,T)
        self.assertEqual(expired["reason"],"expired")

    def test_disconnect_recovery_is_bounded(self):
        from unittest.mock import patch
        from apex.tape import recover
        import aiohttp
        with tempfile.TemporaryDirectory() as tmp:
            s = Storage(Path(tmp),Policy(reserve_mib=1))
            with patch("apex.tape.capture") as fn,patch("apex.tape.asyncio.sleep") as sleep:
                fn.side_effect = [TimeoutError(),aiohttp.ServerDisconnectedError(),dict(bytes=32)]
                self.assertEqual(asyncio.run(recover(s)),dict(attempts=3,bytes=32))
                self.assertEqual([c.args[0] for c in sleep.call_args_list],[1,2])
                fn.side_effect = ValueError("bad data")
                with self.assertRaises(ValueError):
                    asyncio.run(recover(s))
                self.assertEqual(fn.call_count,4)
                fn.side_effect = TimeoutError()
                with self.assertRaises(TimeoutError):
                    asyncio.run(recover(s))
                self.assertEqual(fn.call_count,7)
