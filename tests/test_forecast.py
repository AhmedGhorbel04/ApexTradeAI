import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from apex.archive import HOUR,digest
from apex.features import features
from apex.forecast import estimate, settle, update
from apex.learning import train
from apex.market import DAY,MINUTE,PAIRS
from apex.models import fit,labels,matrix,predict

T = 21000*DAY


class ForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = random.Random(84)
        cls.rows = [(T+(i-720)*HOUR,100,105,95,100+rng.uniform(-2,2),10000) for i in range(720)]
        cls.model = train(cls.rows,cls.rows)
        cls.artifact = dict(day=T//DAY,models=dict.fromkeys(PAIRS,cls.model),promotion=False)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.model_path = self.folder/f"model-{T//DAY}.json"
        self.model_path.write_text(json.dumps(self.artifact))
        state = dict(day=T//DAY,last=T//DAY,hash=digest(self.artifact))
        (self.folder/"state.json").write_text(json.dumps(state))
        self.history = Mock()
        self.history.bars.return_value = self.rows[-49:]

    def test_equivalent_to_pinned_estimators(self):
        x, _ = matrix(self.rows,self.rows,48,666)
        estimators = fit(x,labels(self.rows,48,672))
        val,_ = matrix(self.rows,self.rows,719,720)
        expected = predict(estimators,val)["logistic"][0]
        got = estimate(self.model,features(self.rows,self.rows,719)[0])
        for value,name in zip(expected,("p_up","mean","downside","volatility"),strict=True):
            self.assertAlmostEqual(value,got[name],places=10)
        self.assertTrue(0<=got["entropy"]<=1)

    def test_settlement(self):
        def tick(t):
            return update(self.history,self.folder,t,lambda:t/1000+20)
        result = tick(T)
        forecast = result["latest"]
        self.assertEqual(result,tick(T+MINUTE))
        self.assertEqual(self.history.bars.call_count,2)
        end = forecast["end"]
        self.assertIsNone(settle(self.history,forecast,end-1))
        self.history.bars.return_value = [(t,100,102,99,101,1000)
                                          for t in range(end-6*HOUR,end,MINUTE)]
        settled = tick(end)
        self.assertEqual(settled["recent_scored"],1)
        self.assertEqual(settled["competition"][PAIRS[0]]["n"],1)
        self.assertEqual(forecast["pairs"][PAIRS[0]]["league"]["matched"],0)
        self.assertFalse(settled["competition"][PAIRS[0]]["approved"])
        self.assertAlmostEqual(settled["last_score"][PAIRS[0]]["move"],0.01)
        self.history.bars.side_effect = AssertionError("re-scored")
        self.assertEqual(settled,tick(end))
        path = self.folder/"forecasts"/f"{T}.json"
        doc = json.loads(path.read_text())
        doc["data"]["observed"] += 1
        path.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            tick(end)

    def test_late_and_changed(self):
        self.assertEqual(update(self.history,self.folder,T+10*MINUTE,lambda:T/1000+610)["status"],"waiting")
        self.history.bars.assert_not_called()
        self.model_path.write_text("{}")
        with self.assertRaisesRegex(ValueError,"checkpoint"):
            update(self.history,self.folder,T,lambda:T/1000+10)

    def test_receipt_loss_blocks_reissue_and_rescore(self):
        def tick(t):
            return update(self.history,self.folder,t,lambda:t/1000+20)
        forecast = tick(T)["latest"]
        path = self.folder/"forecasts"/f"{T}.json"
        original = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(ValueError,"Missing published forecast"):
            tick(T+MINUTE)
        path.write_bytes(original)
        end = forecast["end"]
        self.history.bars.return_value = [(t,100,102,99,101,1000)
                                          for t in range(end-6*HOUR,end,MINUTE)]
        tick(end)
        self.history.bars.side_effect = AssertionError("lost score was recomputed")
        (path.parent/f"{T}-score.json").unlink()
        with self.assertRaisesRegex(ValueError,"Missing published settlement"):
            tick(end)
        (self.folder/"forecast-index.json").unlink()
        with self.assertRaisesRegex(ValueError,"Missing forecast index"):
            tick(end)

    def test_recovery_before_index_commit(self):
        from apex.forecast import save
        from unittest.mock import patch
        def interrupt(path,data):
            if path.name=="forecast-index.json" and data["files"]:
                raise OSError("interrupted")
            save(path,data)
        with patch("apex.forecast.save",side_effect=interrupt), self.assertRaises(OSError):
            update(self.history,self.folder,T,lambda:T/1000+15)
        self.history.bars.side_effect = AssertionError("reissued")
        out = update(self.history,self.folder,T,lambda:T/1000+25)
        self.assertEqual(out["latest"]["observed"],T+15000)
        from apex.forecast import read
        path = self.folder/"forecasts"/f"{T}.json"
        item = read(path)
        item["model"] = "different"
        save(path,item)
        with self.assertRaisesRegex(ValueError,"Conflicting forecast"):
            update(self.history,self.folder,T,lambda:T/1000+30)

    def test_closed_refit_comparison(self):
        from apex.learning import regression
        old = dict(self.artifact,day=self.artifact["day"]-14)
        result = regression([self.rows,self.rows],old,self.artifact)
        self.assertTrue(all(r["review"] and r["n"]==3 for r in result.values()))
        changed = self.rows.copy()
        changed[-1] = (*changed[-1][:4],98,10000)
        self.assertEqual(result,regression([changed,self.rows],old,self.artifact))
        with self.assertRaises(ValueError):
            regression([self.rows,self.rows],self.artifact,self.artifact)
