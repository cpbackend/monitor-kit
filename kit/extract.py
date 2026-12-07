# -*- coding: utf-8 -*-
"""Extract a value (scalar or list) from an HTTP response per monitor config."""
import re


def json_get(obj, path):
    """Tiny dot-path getter supporting data.items[0].price style paths."""
    if not path:
        return obj
    cur = obj
    for part in str(path).split("."):
        if part == "":
            continue
        name = re.sub(r"\[\d+\]", "", part)
        if name:
            cur = cur[name]
        for idx in re.findall(r"\[(\d+)\]", part):
            cur = cur[int(idx)]
    return cur


def extract(monitor, resp):
    mtype = monitor["type"]
    ex = monitor.get("extract") or {}

    if mtype == "http_json":
        value = json_get(resp.json(), ex.get("path"))
        pluck = ex.get("pluck")
        if pluck and isinstance(value, list):
            return [item.get(pluck, "") if isinstance(item, dict) else item
                    for item in value]
        return value

    text = resp.text

    if mtype in ("http_html", "http_css"):
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(text, "lxml")
        sel = ex.get("selector")
        els = soup.select(sel) if sel else []
        attr = ex.get("attr")

        def val(e):
            if attr:
                return (e.get(attr) or "").strip()
            return e.get_text(strip=True)

        if ex.get("many"):
            return [val(e) for e in els]
        if not els:
            raise ValueError("selector matched nothing: %s" % sel)
        return val(els[0])

    if mtype in ("http_regex", "http_text"):
        pat = ex.get("regex", "")
        flags = re.S | re.I
        if ex.get("many"):
            return re.findall(pat, text, flags)
        m = re.search(pat, text, flags)
        if not m:
            raise ValueError("regex matched nothing: %s" % pat)
        return m.group(1) if m.groups() else m.group(0)

    raise ValueError("unknown monitor type: %s" % mtype)