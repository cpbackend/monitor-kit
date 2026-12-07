# -*- coding: utf-8 -*-
"""MonitorKit CLI.

    python monitor.py test                 # fetch + show values, no state / no alerts
    python monitor.py run                  # one pass: detect change, alert, save state
    python monitor.py loop --interval 300  # keep running (Ctrl+C to stop)
    python monitor.py list                 # list configured monitors

    --config PATH   alternate config file
    --only a,b      only these monitor names
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from kit import config as cfgmod      # noqa: E402
from kit import extract as extmod     # noqa: E402
from kit import http as httpmod       # noqa: E402
from kit import notify as notifymod   # noqa: E402
from kit import rules as rulesmod     # noqa: E402
from kit import state as statemod     # noqa: E402


def log(msg):
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(os.path.join(ROOT, "logs", "monitor.log"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def build_client(settings):
    return httpmod.PoliteClient(
        ua=settings["user_agent"],
        min_host_interval=settings["min_host_interval_sec"],
        respect_robots=settings["respect_robots"],
        timeout=settings["timeout_sec"],
        retries=settings["retries"],
        proxy=settings.get("proxy"),
    )


def run_once(cfg, client, conn, only=None, do_state=True, do_alert=True):
    alerts = 0
    for m in cfg["monitors"]:
        if only and m["name"] not in only:
            continue
        if not m.get("enabled", True):
            log("skip (disabled): %s" % m["name"])
            continue
        try:
            resp = client.get(m["url"])
            value = extmod.extract(m, resp)
            prev = statemod.get_prev(conn, m["name"]) if do_state else None
            ev = rulesmod.evaluate(m, value, prev)
            val_json = json.dumps(value, ensure_ascii=False)
            tag = "ALERT" if ev["alert"] else "ok"
            log("%-5s %-14s value=%s  %s" % (tag, m["name"], str(value)[:70], ev["reason"]))
            if ev["alert"]:
                if do_alert:
                    channels = dict(cfg["channels"])
                    channels["console"] = False  # this line already logged the alert
                    notifymod.send(channels, m, ev, log)
                if do_state:
                    statemod.record(conn, m["name"], ev["reason"], val_json)
                alerts += 1
            if do_state:
                statemod.set_state(conn, m["name"], val_json)
        except Exception as exc:  # noqa: BLE001
            log("ERROR %-12s %r" % (m["name"], exc))
    return alerts


def main():
    ap = argparse.ArgumentParser(description="MonitorKit")
    ap.add_argument("cmd", choices=["test", "run", "loop", "list"])
    ap.add_argument("--config", default=os.path.join(ROOT, "config.json"))
    ap.add_argument("--state", default=os.path.join(ROOT, "state.db"))
    ap.add_argument("--only", default=None)
    ap.add_argument("--interval", type=int, default=300)
    args = ap.parse_args()

    cfg = cfgmod.load(args.config)
    only = [x.strip() for x in args.only.split(",")] if args.only else None

    if args.cmd == "list":
        for m in cfg["monitors"]:
            print("%-14s %-10s %-4s %s" % (
                m["name"], m["type"], "on" if m.get("enabled", True) else "off", m["url"]))
        return 0

    client = build_client(cfg["settings"])
    conn = statemod.connect(args.state)

    if args.cmd == "test":
        run_once(cfg, client, conn, only=only, do_state=False, do_alert=False)
        return 0
    if args.cmd == "run":
        run_once(cfg, client, conn, only=only)
        return 0
    if args.cmd == "loop":
        log("loop every %ss (Ctrl+C to stop)" % args.interval)
        try:
            while True:
                run_once(cfg, client, conn, only=only)
                time.sleep(args.interval)
        except KeyboardInterrupt:
            log("stopped")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())