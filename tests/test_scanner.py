import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from apex.scanner import Filters, refresh, scan
from apex.storage import Policy, Storage

NOW = 1797527040000


def row(symbol="ABCUSDT", **changes):
    return dict(symbol=symbol, openPrice="100", lastPrice="105", lowPrice="99", highPrice="106",
                quoteVolume="3000000", bidPrice="104.99", askPrice="105.01", bidQty=20,
                askQty=20, closeTime=NOW, openTime=NOW - 86400000) | changes


class ScannerTests(unittest.TestCase):
    def test_filter(self):
        for invalid in (row(closeTime=NOW+1), row(closeTime=NOW-120000), row("ABCUSD"),
                        row("ABCUPUSDT"), row(bidQty=0), row(askPrice=110), row(quoteVolume="inf"),
                        row(lowPrice=1), row(quoteVolume=1), row(askPrice=90), {}, "text"):
            self.assertEqual(scan([invalid], NOW, Filters())["eligible"], 0)
        self.assertEqual(scan([row(), row()], NOW, Filters())["eligible"], 0)

    def test_rank_and_abstain(self):
        rows = [row(), row("DEFUSDT", openPrice=104), row("GHIUSDT", openPrice=104)]
        self.assertEqual(scan(rows, NOW, Filters())["watchlist"][0]["symbol"], "ABCUSDT")
        self.assertEqual(scan(rows, NOW, Filters(fee_bps=300))["watchlist"], [])
        self.assertEqual(scan([row()], NOW, Filters())["watchlist"], [])

    def test_previous(self):
        prev = scan([row()], NOW, Filters())["universe"]
        new = row(closeTime=NOW+300000, openTime=NOW+300000-86400000, quoteVolume=6000000)
        result = scan([new], NOW+300000, Filters(), prev)
        self.assertEqual(result["universe"]["ABCUSDT"]["volume_change"], 1)

    @patch("time.time", return_value=NOW / 1000)
    @patch("time.time_ns", return_value=NOW * 1000000)
    def test_cache(self, *_):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "configs").mkdir()
            (root / "configs/scanner.toml").write_text("")
            store = Storage(root, Policy(reserve_mib=1))
            source = Mock()
            source.tickers.return_value = [row()]
            self.assertFalse(refresh(store, source)["cached"])
            self.assertTrue(refresh(store, source)["cached"])
            source.tickers.assert_called_once()
