import unittest
from apex.agent_lab import episode, reward, learn
from apex.market import PAIRS
from apex.archive import HOUR,START


class EpisodeTests(unittest.TestCase):
    def test_flat_cost(self):
        rows = [(START+i*HOUR,100,101,99,100,1000) for i in range(120)]
        self.assertEqual(reward(episode(PAIRS[0],rows,48,False)),0)
        self.assertLess(reward(episode(PAIRS[0],rows,48,True)),0)
        self.assertEqual(learn(PAIRS[0],rows,rows,90),learn(PAIRS[0],rows[:90],rows[:90],90))
        with self.assertRaises(ValueError):
            episode(PAIRS[0],rows,48,2)

    def test_impossible_exit(self):
        rows = [(START+i*HOUR,100,101,99,100,1000 if i < 60 else 0) for i in range(120)]
        outcome = episode(PAIRS[0],rows,48,True)
        self.assertEqual(outcome["unresolved"],1)
        self.assertLess(reward(outcome),-0.01)
