import unittest
from apex.context import book, events, visible
from apex.market import DAY


class ContextTests(unittest.TestCase):
    def test_point_in_time(self):
        msg = "<item><title>Bank stress</title><pubDate>Thu, 01 Jan 1970 00:00:00 GMT</pubDate></item>"
        xml = ("<rss><channel>"+msg*2+"</channel></rss>").encode()
        records = events(xml,"monetary",DAY)
        self.assertEqual(len(records),1)
        self.assertFalse(visible(records,DAY-1))
        self.assertEqual(visible(records,DAY)[0]["tone"],-1)
        self.assertFalse(events(xml,"monetary",31*DAY))
        with self.assertRaises(ValueError):
            events(b"<!DOCTYPE bad>"+xml,"regulatory",DAY)

    def test_book(self):
        raw = dict(bids=[(100-i,2) for i in range(10)],asks=[(101+i,1) for i in range(10)])
        self.assertGreater(book(raw)["imbalance"],0)
        raw["asks"][0] = (99,1)
        with self.assertRaises(ValueError):
            book(raw)
