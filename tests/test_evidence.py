import unittest

from scripts.evidence import classify, reconcile


class EvidenceTests(unittest.TestCase):
    def test_platform_identity_and_stale_evidence(self):
        inventory = dict(snapshot="a",requirements=40)
        rows = {f"{i}-01":dict(status="Partial",evidence="all") for i in range(1,41)}
        win = dict(platform="win32",inventory=inventory,rows=rows,summary=dict(skipped=0,tests=1))
        linux = dict(win,platform="linux")
        self.assertEqual(len(reconcile(inventory,win,linux)),40)
        for wrong in (win,dict(linux,inventory=dict(inventory,snapshot="b")),
                      dict(linux,summary=dict(skipped=1,tests=1)),dict(linux,rows={})):
            with self.assertRaises(ValueError):
                reconcile(inventory,win,wrong)
        rows["1-01"]["evidence"] = "some"
        with self.assertRaises(ValueError):
            reconcile(inventory,win,linux)

    def test_narrow_test_mapping(self):
        row = "| 1-01 | Test | Partial | `apex/a.py`, `apex/b.py` | `tests/test_a.py` | Example |"
        _,result = classify(row,{"tests/test_a.py":["apex/a.py"],"tests/test_b.py":["apex/b.py"]})
        self.assertEqual(result["evidence"],"some")
        self.assertEqual(result["unseen"],["apex/b.py"])
        self.assertEqual(classify(row,{})[1]["evidence"],"unobserved")
