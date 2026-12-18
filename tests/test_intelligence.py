import tempfile
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

from apex.intelligence import collect,dominance,parse,visible,latest,save
from apex.observer import refresh_public
from apex.market import DAY
from apex.storage import Policy,Storage

NOW = 20000*DAY


def index():
    return dict(metadata={"error":None},data=[
        dict(value="52",timestamp=str(NOW//1000)),
        dict(value="43",timestamp=str((NOW-DAY)//1000))])


class IntelligenceTests(unittest.TestCase):
    def test_timed_out_worker_never_retries_in_same_slot(self):
        with tempfile.TemporaryDirectory() as tmp, patch("apex.observer.subprocess.run") as child:
            store = Storage(Path(tmp).resolve(),Policy(reserve_mib=1))
            child.side_effect = subprocess.TimeoutExpired("public",45)
            slot = refresh_public(store,3600,None)
            self.assertEqual(slot,1)
            self.assertEqual(refresh_public(store,3900,slot),slot)
            child.assert_called_once()
            self.assertTrue((store.data/"public-context-error.json").exists())

    def test_bounded_scheduler_and_opt_out(self):
        with tempfile.TemporaryDirectory() as tmp, patch("apex.observer.subprocess.run") as child:
            store = Storage(Path(tmp).resolve(),Policy(reserve_mib=1))
            slot = refresh_public(store,3600,None)
            self.assertEqual(refresh_public(store,3700,slot),slot)
            self.assertEqual(child.call_args.kwargs["timeout"],45)
            (store.data/"DISABLE-CONTEXT").touch()
            self.assertEqual(refresh_public(store,7400,slot),slot)
            child.assert_called_once()

    def test_publication_and_receipt(self):
        sample = parse("sentiment",index(),NOW+100)
        self.assertEqual(sample["daily_change"],9)
        record = dict(values={"sentiment":sample})
        self.assertFalse(visible(record,NOW))
        self.assertTrue(visible(record,NOW+101))
        self.assertFalse(visible(record,NOW+3*DAY))
        with self.assertRaises(ValueError):
            parse("sentiment",index(),NOW-1)
        context = dict(metadata={"error":None},data=dict(last_updated=NOW//1000,
            bitcoin_percentage_of_market_cap=55,quotes={"USD":{"total_market_cap":10000}}))
        row = parse("global",context,NOW)
        self.assertFalse(visible(dict(values={"global":row}),NOW))
        btc = dict(metadata={"error":None},data={"1":dict(symbol="BTC",last_updated=NOW//1000,
                   quotes={"USD":{"market_cap":5500}})})
        for v in (0.55,55):
            self.assertAlmostEqual(dominance(dict(row,reported_share=v),btc,NOW)["btc_percent"],55)
        with self.assertRaises(ValueError):
            dominance(dict(row,reported_share=25),btc,NOW)
        with self.assertRaises(ValueError):
            parse("global",context,NOW+DAY)

    def test_chain_continuity(self):
        rows = [dict(id=f"{i:064x}",previousblockhash=f"{i+1:064x}",height=1000000-i,
                     timestamp=NOW//1000-i*600,tx_count=100) for i in range(10)]
        self.assertEqual(parse("blocks",rows,NOW)["last_ten_transactions"],1000)
        rows[0]["previousblockhash"] = "0"*64
        with self.assertRaises(ValueError):
            parse("blocks",rows,NOW)

    def test_partial_snapshot_is_cached(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp).resolve(),Policy(reserve_mib=1))
            getter = Mock(side_effect=[index(),TimeoutError(),ValueError()])
            args = store,getter,lambda:NOW/1000
            item = collect(*args)
            self.assertEqual(set(item["values"]),{"sentiment"})
            self.assertEqual(len(item["errors"]),2)
            self.assertEqual(collect(*args),item)
            self.assertEqual(getter.call_count,3)
            save(store.data/"public-context/latest.json",item)
            self.assertIn("sentiment",latest(store,NOW)["values"])
            self.assertEqual(latest(store,NOW+DAY),{})
