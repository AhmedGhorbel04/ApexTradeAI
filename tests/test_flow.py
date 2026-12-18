import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from apex.flow import fetch,minute_flow,reconcile
from apex.history import History
from apex.market import DAY,MINUTE,PAIRS
from apex.storage import Policy,Storage

T = 20000*DAY
BAR = (T,100,101,100,101,3)
RAW = [dict(a=40,T=T,p="100",q="2",m=False),dict(a=41,T=T+31000,p="101",q="1",m=True)]


class FlowTests(unittest.TestCase):
    def test_candle_and_cached_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            h = History(store)
            src = Mock()
            src.aggregates.return_value = RAW
            pair = PAIRS[0]
            try:
                h.write(pair,T//DAY,{T:BAR})
                args = h,src,pair,T,T+2*MINUTE
                report = minute_flow(*args)
                self.assertEqual(report["buy_usdt"],200)
                self.assertEqual(report["sell_usdt"],101)
                self.assertEqual(report,minute_flow(*args))
                src.aggregates.assert_called_once()
                file = next((store.data/"aggregate-trades").glob("*.json"))
                file.write_text(json.dumps(dict(report,digest="changed")))
                with self.assertRaises(ValueError):
                    minute_flow(*args)
            finally:
                h.db.close()

    def test_bounded_split(self):
        source = Mock()
        source.aggregates.side_effect = [[{}]*1000,RAW[:1],RAW[1:]]
        items = fetch(source,PAIRS[0],T)
        self.assertEqual(reconcile(items,BAR)["count"],2)
        for bad in (items*2,items[1:],items[::-1]):
            with self.assertRaises(ValueError):
                reconcile(bad,BAR)
        source.aggregates.side_effect = None
        source.aggregates.return_value = [{}]*1000
        with self.assertRaisesRegex(ValueError,"budget"):
            fetch(source,PAIRS[0],T)

    def test_stale_maker_and_cutoff(self):
        source = Mock()
        for change in ({"T":T+MINUTE},{"m":"false"},{"p":True}):
            source.aggregates.return_value = [dict(RAW[0],**change)]
            with self.assertRaises(ValueError):
                fetch(source,PAIRS[0],T)
