# -*- coding: utf-8 -*-
"""Run the whole MonitorKit flow against a local server. No network required.

    python demo/run_demo.py
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "demo"))

from serve import reset, start_server            # noqa: E402
from monitor import build_client, run_once       # noqa: E402
from kit import config as cfgmod                 # noqa: E402
from kit import state as statemod                # noqa: E402


def main():
    reset()
    httpd, _, port = start_server(0)  # ephemeral port, avoids collisions

    raw_path = os.path.join(ROOT, "demo", "demo-config.json")
    with open(raw_path, encoding="utf-8") as fh:
        raw = json.load(fh)
    for monitor in raw["monitors"]:
        monitor["url"] = monitor["url"].replace("127.0.0.1:8765", "127.0.0.1:%d" % port)

    tmp_cfg = tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8")
    try:
        json.dump(raw, tmp_cfg, ensure_ascii=False)
        tmp_cfg.close()
        cfg = cfgmod.load(tmp_cfg.name)

        db_fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(db_fd)
        conn = statemod.connect(db_path)

        print("=" * 66)
        print("MonitorKit offline demo")
        print("local server : http://127.0.0.1:%d" % port)
        print("config       : demo/demo-config.json")
        print("=" * 66)

        client = build_client(cfg["settings"])
        print("\n--- pass 1: build baseline ---")
        first = run_once(cfg, client, conn)
        print("alerts: %d (expected 0)" % first)

        print("\n--- pass 2: values changed ---")
        second = run_once(cfg, client, conn)
        print("alerts: %d (expected 3)" % second)

        rows = conn.execute(
            "SELECT name, reason FROM alerts ORDER BY id").fetchall()
        print("\n--- stored alerts (%d) ---" % len(rows))
        for name, reason in rows:
            print("  %-14s %s" % (name, reason))

        conn.close()
        os.unlink(db_path)
        ok = (first == 0 and second == 3 and len(rows) == 3)
        print("\n%s" % ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    finally:
        httpd.shutdown()
        httpd.server_close()
        try:
            os.unlink(tmp_cfg.name)
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
