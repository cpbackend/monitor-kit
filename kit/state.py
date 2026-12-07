# -*- coding: utf-8 -*-
"""SQLite state: last value per monitor + alert history (dedupe / audit)."""
import sqlite3
import time


def connect(path):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS monitor_state("
        "name TEXT PRIMARY KEY, last_json TEXT, last_ts INTEGER)")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS alerts("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, name TEXT, "
        "reason TEXT, value_json TEXT)")
    conn.commit()
    return conn


def get_prev(conn, name):
    row = conn.execute("SELECT last_json FROM monitor_state WHERE name=?", (name,)).fetchone()
    return row[0] if row else None


def set_state(conn, name, value_json):
    conn.execute(
        "INSERT INTO monitor_state(name,last_json,last_ts) VALUES(?,?,?) "
        "ON CONFLICT(name) DO UPDATE SET last_json=excluded.last_json, "
        "last_ts=excluded.last_ts",
        (name, value_json, int(time.time())))
    conn.commit()


def record(conn, name, reason, value_json):
    conn.execute(
        "INSERT INTO alerts(ts,name,reason,value_json) VALUES(?,?,?,?)",
        (int(time.time()), name, reason, value_json))
    conn.commit()