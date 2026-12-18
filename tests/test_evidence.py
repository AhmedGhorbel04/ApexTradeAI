import unittest

from scripts.evidence import classify


class EvidenceTests(unittest.TestCase):
    def test_narrow_test_mapping(self):
        row = "| 1-01 | Test | Partial | `apex/a.py`, `apex/b.py` | `tests/test_a.py` | Example |"
        _,result = classify(row,{"tests/test_a.py":["apex/a.py"],"tests/test_b.py":["apex/b.py"]})
        self.assertEqual(result["evidence"],"some")
        self.assertEqual(result["unseen"],["apex/b.py"])
        self.assertEqual(classify(row,{})[1]["evidence"],"unobserved")
