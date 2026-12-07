# -*- coding: utf-8 -*-
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from kit import extract  # noqa: E402


class FakeResponse:
    def __init__(self, json_data=None, text=""):
        self._json = json_data
        self.text = text

    def json(self):
        return self._json


class ExtractTests(unittest.TestCase):
    def test_json_dot_path(self):
        data = {"data": {"items": [{"price": 12.5}]}}
        self.assertEqual(extract.json_get(data, "data.items[0].price"), 12.5)

    def test_json_root_when_path_empty(self):
        data = [1, 2, 3]
        self.assertEqual(extract.json_get(data, ""), data)

    def test_json_pluck_list_field(self):
        data = {"hits": [{"title": "A", "id": 1}, {"title": "B", "id": 2}]}
        m = {"type": "http_json", "extract": {"path": "hits", "pluck": "title"}}
        self.assertEqual(extract.extract(m, FakeResponse(json_data=data)), ["A", "B"])

    def test_html_text(self):
        html = "<html><body><h1>Hello</h1></body></html>"
        m = {"type": "http_html", "extract": {"selector": "h1"}}
        self.assertEqual(extract.extract(m, FakeResponse(text=html)), "Hello")

    def test_html_many_attrs(self):
        html = '<ul><li><a href="/a">A</a></li><li><a href="/b">B</a></li></ul>'
        m = {"type": "http_html", "extract": {"selector": "li a", "attr": "href", "many": True}}
        self.assertEqual(extract.extract(m, FakeResponse(text=html)), ["/a", "/b"])

    def test_regex_group(self):
        m = {"type": "http_regex", "extract": {"regex": r"stock:\s*(\d+)"}}
        self.assertEqual(extract.extract(m, FakeResponse(text="stock: 42")), "42")

    def test_html_selector_miss_raises(self):
        m = {"type": "http_html", "extract": {"selector": ".missing"}}
        with self.assertRaises(ValueError):
            extract.extract(m, FakeResponse(text="<html></html>"))


if __name__ == "__main__":
    unittest.main()
