# -*- coding: utf-8 -*-
"""Evaluate a monitor's rule against the current vs previous value."""
import json
import re


def _num(v):
    if isinstance(v, bool):
        return float(int(v))
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    for ch in ("$", "￥", "¥", "%"):
        s = s.replace(ch, "")
    return float(s)


def _cmp(cur, op, ref):
    if op == ">=":
        return cur >= ref
    if op == "<=":
        return cur <= ref
    if op == ">":
        return cur > ref
    if op == "<":
        return cur < ref
    if op == "==":
        return cur == ref
    if op == "!=":
        return cur != ref
    raise ValueError("bad op: %s" % op)


def evaluate(monitor, value, prev_json):
    """Return {alert, reason, current}. `prev_json` is the stored JSON string or None."""
    rule = monitor.get("rule") or {}
    kind = rule.get("kind", "change")
    prev = json.loads(prev_json) if prev_json not in (None, "") else None
    first = prev is None
    cur = value
    alert = False
    reason = ""

    if kind == "change":
        alert = (not first) and (cur != prev)
        reason = ("baseline %s" % cur) if first else ("%s -> %s" % (prev, cur))

    elif kind == "pct_change":
        c = _num(cur)
        if first or prev is None:
            alert = bool(rule.get("alert_on_first_run"))
            reason = "baseline %s" % c
        else:
            p = _num(prev)
            if p == 0:
                reason = "previous is 0, skipped"
            else:
                pct = (c - p) / p * 100.0
                thr = float(rule.get("threshold", 1.0))
                direction = rule.get("direction", "any")
                if direction == "up":
                    alert = pct >= thr
                elif direction == "down":
                    alert = pct <= -thr
                else:
                    alert = abs(pct) >= thr
                reason = "%s -> %s (%+.2f%%) threshold %s%%" % (p, c, pct, thr)

    elif kind == "threshold":
        c = _num(cur)
        op = rule.get("op", ">=")
        ref = _num(rule.get("value"))
        alert = _cmp(c, op, ref)
        reason = "%s %s %s" % (c, op, ref)

    elif kind == "contains":
        text = str(cur)
        kw = str(rule.get("keyword", ""))
        occurrence = rule.get("occurrence", "appear")
        present = kw in text
        prev_present = False if first else (kw in str(prev))
        if occurrence == "disappear":
            alert = (not first) and prev_present and (not present)
        else:
            alert = present and (not prev_present)
            if first and rule.get("alert_on_first_run"):
                alert = present
        reason = "keyword '%s' %s" % (kw, "present" if present else "absent")

    elif kind == "regex":
        text = str(cur)
        pat = rule.get("pattern", "")
        present = re.search(pat, text) is not None
        prev_present = False if first else (re.search(pat, str(prev)) is not None)
        occurrence = rule.get("occurrence", "appear")
        if occurrence == "disappear":
            alert = (not first) and prev_present and (not present)
        else:
            alert = present and (not prev_present)
            if first and rule.get("alert_on_first_run"):
                alert = present
        reason = "regex '%s' %s" % (pat, "hit" if present else "miss")

    elif kind == "new_items":
        cur_list = [str(x) for x in (cur if isinstance(cur, list) else [cur])]
        prev_list = prev if isinstance(prev, list) else []
        prev_set = set(str(x) for x in prev_list)
        new = [x for x in cur_list if x not in prev_set]
        if first:
            alert = bool(rule.get("alert_on_first_run")) and bool(cur_list)
            reason = "baseline %d items" % len(cur_list)
        else:
            alert = len(new) > 0
            preview = ", ".join(new[:5])
            reason = "new %d item(s)%s" % (len(new), (": " + preview) if new else "")
    else:
        raise ValueError("unknown rule kind: %s" % kind)

    return {"alert": alert, "reason": reason, "current": value}