import http.client
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.dashboard import server,snapshot
from apex.storage import Policy,Storage


class DashboardTests(unittest.TestCase):
    def test_storage_cache_display_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            with patch.object(store,"measure",wraps=store.measure) as measure:
                first,prior = snapshot(store)
                (store.data/"HALT").touch()
                second,_ = snapshot(store,prior)
                self.assertTrue(second["halted"])
                self.assertFalse(first["halted"])
                self.assertEqual(measure.call_count,1)
                store.admit()
                self.assertEqual(measure.call_count,2)
                snapshot(store,(*prior[:2],prior[2]-31,prior[3]))
                self.assertEqual(measure.call_count,3)

    def test_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Storage(Path(tmp),Policy(reserve_mib=1))
            with server(storage,0) as app:
                thread = threading.Thread(target=app.serve_forever,daemon=True)
                thread.start()
                try:
                    port = app.server_port
                    def request(method, endpoint, headers=None):
                        c = http.client.HTTPConnection("127.0.0.1",port,timeout=5)
                        c.request(method,endpoint,headers=headers or {})
                        r = c.getresponse()
                        data = r.read().decode()
                        c.close()
                        return r.status,data
                    status, page = request("GET","/")
                    self.assertEqual(status,200)
                    nonce = re.search('script nonce="([^"]+)"',page)[1]
                    self.assertIn("resources",json.loads(request("GET","/api")[1]))
                    self.assertEqual(request("GET","/api",{"Host":"remote.example"})[0],403)
                    self.assertEqual(request("POST","/halt")[0],403)
                    headers = {"Origin":f"http://127.0.0.1:{port}","X-Apex":nonce}
                    with patch("apex.dashboard.subprocess.Popen") as start:
                        journal = storage.data/"supervise-run.json"
                        journal.write_text('[{"event":"retry_limit"}]')
                        self.assertEqual(request("POST","/start",headers)[0],409)
                        journal.write_text('[{"event":"stopped","code":0}]')
                        (storage.data/"STOP").touch()
                        self.assertEqual(request("POST","/start",headers)[0],200)
                        start.assert_called_once()
                        self.assertEqual(start.call_args.args[0][-1],"watch-run")
                        self.assertFalse((storage.data/"STOP").exists())
                    self.assertEqual(request("POST","/halt",headers)[0],200)
                    self.assertTrue((storage.data/"HALT").exists())
                    self.assertEqual(request("POST","/start",headers)[0],409)
                    self.assertEqual(request("POST","/resume",headers)[0],404)
                    self.assertEqual(request("POST","/stop",headers)[0],200)
                finally:
                    app.shutdown()
                    thread.join(3)

    def test_feed_staleness_and_config_allowlist(self):
        from apex.dashboard import availability
        from apex.market import PAIRS
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            cycle = dict(complete=True,cutoff_ms=60000,pairs={p:dict(complete=True,
                         quote=dict(observed_ms=61000)) for p in PAIRS})
            self.assertTrue(all(q["available"] for q in availability(store,cycle,63)["feeds"]))
            self.assertFalse(any(q["available"] for q in availability(store,cycle,211)["feeds"]))
            (store.data/"spot-retry-until").write_text("bad")
            view,_ = snapshot(store)
            self.assertIsNone(view["availability"]["wait_seconds"])
            self.assertTrue(view["availability"]["alerts"])
            self.assertEqual(set(view["settings"]),{"reserve_mib","budget_mib","history_minutes",
                                                     "pages_per_cycle","log_copies"})
