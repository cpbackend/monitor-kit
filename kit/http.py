# -*- coding: utf-8 -*-
"""Polite HTTP client: identifiable UA, per-host rate limit, robots.txt, retries."""
import time
import urllib.parse
import urllib.robotparser

import requests


class PoliteClient:
    def __init__(self, ua, min_host_interval=1.0, respect_robots=True,
                 timeout=15, retries=2, proxy=None):
        self.ua = ua
        self.min_host_interval = float(min_host_interval)
        self.respect_robots = bool(respect_robots)
        self.timeout = timeout
        self.retries = int(retries)

        self.session = requests.Session()
        self.session.trust_env = False  # direct by default; pass proxy= to opt in
        if proxy:
            self.session.proxies = {"http": proxy, "https": proxy}
        self.session.headers.update({"User-Agent": ua, "Accept": "*/*"})

        self._robots = {}
        self._last = {}

    @staticmethod
    def _base(url):
        p = urllib.parse.urlsplit(url)
        return "%s://%s" % (p.scheme, p.netloc)

    def _allowed(self, url):
        """Return (can_fetch, crawl_delay_seconds). robots.txt cached per host."""
        if not self.respect_robots:
            return True, 0
        base = self._base(url)
        rp = self._robots.get(base)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.session.get(base + "/robots.txt", timeout=self.timeout)
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except Exception:  # noqa: BLE001 - no robots.txt => allow
                rp.parse([])
            self._robots[base] = rp
        try:
            delay = rp.crawl_delay(self.ua) or 0
        except Exception:  # noqa: BLE001
            delay = 0
        return rp.can_fetch(self.ua, url), delay

    def _throttle(self, base, delay):
        interval = max(self.min_host_interval, float(delay or 0))
        wait = interval - (time.time() - self._last.get(base, 0.0))
        if wait > 0:
            time.sleep(wait)
        self._last[base] = time.time()

    def get(self, url):
        base = self._base(url)
        allowed, delay = self._allowed(url)
        if not allowed:
            raise PermissionError("robots.txt disallows %s" % url)

        last = None
        for attempt in range(self.retries + 1):
            try:
                self._throttle(base, delay)
                r = self.session.get(url, timeout=self.timeout)
                if r.status_code == 429:
                    raise RuntimeError("HTTP 429 rate limited")
                r.raise_for_status()
                return r
            except Exception as exc:  # noqa: BLE001
                last = exc
                if attempt < self.retries:
                    time.sleep(1.0 * (attempt + 1))
        raise last