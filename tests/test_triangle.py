import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

from apex.market import PAIRS
from apex.opportunities import loop_return
from apex.storage import Storage,Policy
from apex.triangle import SYMBOLS,parse,run,screen


def batch():
    return [dict(start=t,stop=t+5,quotes=[
        dict(symbol=k,bidPrice=str(p),askPrice=str(p),bidQty="100",askQty="100")
        for k,p in zip(SYMBOLS,(100,0.5,50))]) for t in (1000,2100,3200)]


class TriangleTests(unittest.TestCase):
    def test_both_directions_and_lag(self):
        rows = batch()
        for direction in ("btc_first","eth_first"):
            result = screen(rows,direction)
            self.assertAlmostEqual(result["same"]["raw_bps"],0)
            self.assertLess(result["same"]["cost_bps"],0)
            self.assertLess(result["same"]["stress_bps"],result["same"]["cost_bps"])
        q = parse(rows[0])
        expected = loop_return(*(q[k] for k in SYMBOLS),10)
        self.assertAlmostEqual(screen(rows,"btc_first")["same"]["cost_bps"],10000*expected)
        rows[-1]["quotes"][-1]["bidPrice"] = "45"
        self.assertLess(screen(rows,"btc_first")["delayed"]["raw_bps"],-900)
        self.assertAlmostEqual(screen(rows,"btc_first")["same"]["raw_bps"],0)
        self.assertNotIn("ETH/BTC",PAIRS)

    def test_bad_receipts(self):
        rows = batch()
        rows[1]["quotes"][1]["askQty"] = "0.01"
        self.assertIsNone(screen(rows,"btc_first")["delayed"]["cost_bps"])
        rows[2].update(start=10000,stop=10100)
        self.assertEqual(screen(rows,"btc_first")["status"],"gap")
        rows[0]["stop"] += 1000
        self.assertEqual(screen(rows,"btc_first")["status"],"slow")
        rows[1]["quotes"][0]["symbol"] = "OTHER"
        with self.assertRaises(ValueError):
            screen(rows,"btc_first")

    def test_failure_is_recorded_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp).resolve(),Policy(reserve_mib=1))
            with patch("apex.triangle.collect",side_effect=TimeoutError) as collect:
                report = run(store,Mock())
                self.assertEqual(report["samples"],[dict(error="TimeoutError")])
                self.assertEqual(report,run(store,Mock()))
                collect.assert_called_once()

    def test_missing_sealed_input_cannot_trigger_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp).resolve(),Policy(reserve_mib=1))
            folder = store.root/"reports/H1"
            folder.mkdir(parents=True)
            (folder/"report.json").write_text("{}")
            with patch("apex.triangle.collect") as collect, self.assertRaises(ValueError):
                run(store,Mock())
            collect.assert_not_called()
