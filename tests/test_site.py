"""Offline publishing checks, run alongside the original retrieval tests."""
import json
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = "https://sumit6597.github.io/rag-citation-evaluation/"


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.links = []
        self.ids = set()
        self.feed(page.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if a.get("id"):
            self.ids.add(a["id"])


class TestSite(unittest.TestCase):
    def test_local_routes_and_sitemap(self):
        pages = {p.resolve(): Links(p) for p in DOCS.rglob("*.html")}
        urls = set()
        for path, page in pages.items():
            src = path.read_text(encoding="utf-8")
            if '<meta name="robots" content="noindex">' not in src and "<title>" in src:
                url = BASE + ("" if path.name=="index.html" else path.relative_to(DOCS).as_posix())
                self.assertIn(f'<link rel="canonical" href="{url}"', src)
                urls.add(url)
            for href in page.links:
                parts = urlsplit(href)
                if parts.scheme:
                    self.assertEqual(parts.scheme, "https")
                    continue
                target = (path.parent / parts.path).resolve() if parts.path else path
                self.assertIn(target, pages, href)
                if parts.fragment:
                    self.assertIn(parts.fragment, pages[target].ids, href)
        self.assertEqual(urls, {n.text for n in ElementTree.parse(DOCS / "sitemap.xml").findall(".//{*}loc")})

    def test_learning_paths(self):
        for file, paid in [("rag-playground.html","6h1gol9y"), ("rag-citation-playground.html","f25aue2d"), ("index.html","unfzs8bb")]:
            links = Links(DOCS / file).links
            self.assertIn("ai-detective.html", links)
            self.assertIn("https://gum.co/u/"+paid, links)
            self.assertIn("https://gum.co/u/qug362jd", links)
        self.assertIn("film-club-assistant.html", Links(DOCS / "ai-detective.html").links)
        for key, full in [("dates", "rag-playground.html"), ("cards", "rag-citation-playground.html")]:
            frame = Links(DOCS / "practice" / (key + ".html"))
            self.assertIn("picks", frame.ids)
            self.assertTrue(frame.links[0].startswith("https://dev.to/sumit_kumar_0/"))
            self.assertEqual(frame.links[1:], [BASE + full + "?utm_source=dev&utm_medium=embed&utm_campaign=policy_v1",
                                               BASE + "ai-detective.html"])
        for file in ["rag-playground.html", "rag-citation-playground.html", "ai-detective.html", "film-club-assistant.html"]:
            src = (DOCS / file).read_text(encoding="utf-8")
            data = json.JSONDecoder().raw_decode(src.split("const data=",1)[1])[0]
            self.assertEqual(len(data["cases"]),12)
            self.assertFalse(any(s in src for s in ("@DATA@", "@SCRIPT@", "@SPACE_LINK@")))
