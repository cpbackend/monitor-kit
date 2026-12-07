# -*- coding: utf-8 -*-
import json
import os
import socket
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "demo"))

from serve import reset, start_server          # noqa: E402
from monitor import build_client, run_once     # noqa: E402
from kit import config as cfgmod               # noqa: E402
from kit import state as statemod              # noqa: E402


class EndToEndTests(unittest.TestCase):
    def setUp(self):
        reset()
        self.httpd, _, self.port = start_server(0)
        deadline = time.time() + 5
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.05)

        base = "http://127.0.0.1:%d" % self.port
        cfg = {
            "settings": {
                "user_agent": "MonitorKit-test",
                "min_host_interval_sec": 0,
                "respect_robots": True,
                "timeout_sec": 5,
                "retries": 0,
                "proxy": None,
            },
            "channels": {"console": False, "file": False},
            "monitors": [
                {"name": "price", "type": "http_json", "url": base + "/price",
                 "extract": {"path": "price"},
                 "rule": {"kind": "pct_change", "threshold": 1.0}},
                {"name": "catalog", "type": "http_json", "url": base + "/catalog",
                 "extract": {"path": "ids"},
                 "rule": {"kind": "new_items", "alert_on_first_run": False}},
                {"name": "page", "type": "http_html", "url": base + "/page",
                 "extract": {"selector": "#status"},
                 "rule": {"kind": "contains", "keyword": "in stock", "occurrence": "disappear"}},
            ],
        }
        self.cfg_file = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(cfg, self.cfg_file)
        self.cfg_file.close()
        self.cfg = cfgmod.load(self.cfg_file.name)

        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.conn = statemod.connect(self.db_path)

    def tearDown(self):
        self.conn.close()
        self.httpd.shutdown()
        self.httpd.server_close()
        for path in (self.cfg_file.name, self.db_path):
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_two_passes_produce_three_alerts(self):
        client = build_client(self.cfg["settings"])
        self.assertEqual(run_once(self.cfg, client, self.conn), 0)
        self.assertEqual(run_once(self.cfg, client, self.conn), 3)

        rows = self.conn.execute("SELECT name, reason FROM alerts ORDER BY name").fetchall()
        self.assertEqual([r[0] for r in rows], ["catalog", "page", "price"])
        self.assertTrue(all("new" in r[1] or "->" in r[1] or "absent" in r[1] for r in rows))


if __name__ == "__main__":
    unittest.main()
