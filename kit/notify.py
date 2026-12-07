# -*- coding: utf-8 -*-
"""Delivery channels. Secrets are read from environment variables only."""
import json
import os
import smtplib
import time
from email.mime.text import MIMEText

import requests


def _fmt(monitor, ev):
    title = monitor.get("title") or monitor["name"]
    strip = "[ALERT]" if ev["alert"] else "[ok]"
    subject = "%s monitor: %s" % (strip, title)
    lines = [
        "monitor : %s" % title,
        "url     : %s" % monitor["url"],
        "current : %s" % ev["current"],
        "note    : %s" % ev["reason"],
        "time    : %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
    ]
    return subject, "\n".join(lines)


def send(channels, monitor, ev, log):
    subject, body = _fmt(monitor, ev)

    if channels.get("console"):
        print("  %s %-14s %s" % ("[ALERT]" if ev["alert"] else "[ok]   ",
                                 monitor["name"], ev["reason"]))

    if channels.get("file"):
        os.makedirs("logs", exist_ok=True)
        payload = {"ts": int(time.time()), "name": monitor["name"], "alert": ev["alert"],
                   "reason": ev["reason"], "current": ev["current"]}
        with open(os.path.join("logs", "alerts.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")

    em = channels.get("email") or {}
    if em.get("enabled"):
        env_name = em.get("password_env", "MONITOR_SMTP_PASS")
        pwd = os.environ.get(env_name)
        if not pwd:
            log("email skipped: env %s not set" % env_name)
        else:
            try:
                msg = MIMEText(body, "plain", "utf-8")
                msg["Subject"] = subject
                msg["From"] = em["from"]
                msg["To"] = ", ".join(em["to"])
                if em.get("use_ssl", True):
                    srv = smtplib.SMTP_SSL(em["smtp_host"], int(em.get("smtp_port", 465)), timeout=20)
                else:
                    srv = smtplib.SMTP(em["smtp_host"], int(em.get("smtp_port", 587)), timeout=20)
                    srv.starttls()
                srv.login(em["username"], pwd)
                srv.sendmail(em["from"], em["to"], msg.as_string())
                srv.quit()
                log("email sent to %s" % ", ".join(em["to"]))
            except Exception as exc:  # noqa: BLE001
                log("email failed: %r" % exc)

    wh = channels.get("webhook") or {}
    if wh.get("enabled") and wh.get("url"):
        try:
            requests.post(wh["url"],
                          json={"monitor": monitor["name"], "alert": ev["alert"],
                                "reason": ev["reason"], "current": ev["current"]},
                          headers=wh.get("headers") or {}, timeout=15)
            log("webhook sent")
        except Exception as exc:  # noqa: BLE001
            log("webhook failed: %r" % exc)