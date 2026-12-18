import unittest

from apex.league import ticket, result, board, deterioration


class LeagueTests(unittest.TestCase):
    def test_availability_and_conditional_score(self):
        p = dict(regime="bull",p_up=0.7,base=0.5)
        p["league"] = ticket(p,[],0)
        r = result(p,"a",0,6,7,0.01)
        with self.assertRaises(ValueError):
            ticket(p,[r],6)
        self.assertEqual(ticket(p,[r],8)["methods"]["conditional"],7/13)
        self.assertEqual(ticket(dict(p,regime="bear"),[r],8)["methods"]["conditional"],0.5)
        self.assertAlmostEqual(board([r])["model"]["a"]["brier"]["logistic"],.09)
        with self.assertRaises(ValueError):
            board([r,r])

    def test_no_permission_or_early_scoring(self):
        p = dict(regime="bear",p_up=0.6,base=0.5)
        p["league"] = ticket(p,[],0)
        with self.assertRaises(ValueError):
            result(p,"b",0,6,5,0.02)
        self.assertFalse(board([])["approved"])
        self.assertFalse(deterioration([0.2]*90))
        self.assertTrue(deterioration([0.2]*75+[0.6]*15))
        with self.assertRaises(ValueError):
            deterioration([0.2]*75+[float("nan")])
