# -*- coding: utf-8 -*-
"""Load and validate config.json."""
import json

DEFAULTS = {
    "user_agent": "MonitorKit/1.0 (personal monitor; set a contact in config)",
    "min_host_interval_sec": 1.0,
    "respect_robots": True,
    "timeout_sec": 15,
    "retries": 2,
    "proxy": None,
}

REQUIRED_MONITOR_KEYS = ("name", "type", "url", "extract")


def load(path):
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)

    settings = cfg.setdefault("settings", {})
    for k, v in DEFAULTS.items():
        settings.setdefault(k, v)

    cfg.setdefault("channels", {})
    cfg.setdefault("monitors", [])

    seen = set()
    for m in cfg["monitors"]:
        for k in REQUIRED_MONITOR_KEYS:
            if k not in m:
                raise ValueError("monitor %r missing key %r" % (m.get("name"), k))
        if m["name"] in seen:
            raise ValueError("duplicate monitor name: %s" % m["name"])
        seen.add(m["name"])
        m.setdefault("enabled", True)

    if not cfg["monitors"]:
        raise ValueError("no monitors configured in %s" % path)
    return cfg