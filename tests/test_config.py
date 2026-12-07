# -*- coding: utf-8 -*-
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from kit import config  # noqa: E402


def write_config(payload):
    fh = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(payload, fh)
    fh.close()
    return fh.name


class ConfigTests(unittest.TestCase):
    def tearDown(self):
        for path in getattr(self, "paths", []):
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_defaults_are_filled(self):
        path = write_config({"monitors": [
            {"name": "a", "type": "http_json", "url": "https://example.com", "extract": {}}
        ]})
        self.paths = [path]
        cfg = config.load(path)
        self.assertEqual(cfg["settings"]["respect_robots"], True)
        self.assertTrue(cfg["monitors"][0]["enabled"])

    def test_duplicate_names_rejected(self):
        item = {"name": "a", "type": "http_json", "url": "https://example.com", "extract": {}}
        path = write_config({"monitors": [item, dict(item)]})
        self.paths = [path]
        with self.assertRaises(ValueError):
            config.load(path)

    def test_missing_key_rejected(self):
        path = write_config({"monitors": [{"name": "a", "type": "http_json"}]})
        self.paths = [path]
        with self.assertRaises(ValueError):
            config.load(path)


if __name__ == "__main__":
    unittest.main()
