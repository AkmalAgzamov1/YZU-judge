"""The pages for search engines, built from the real app shell without a database."""

import io
import json
import re
import tarfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import seo_prerender

SHELL = (Path(__file__).resolve().parents[2] / "frontend" / "index.html").read_text(encoding = "utf-8")


def page_for(**changes):
    problem = SimpleNamespace(**{
        "id": 7, "uva_id": 100, "title": "The 3n + 1 problem", "description": "Read `n`.",
        "difficulty": "easy", "time_limit_ms": 3000, "memory_limit_mb": 256, "topics": ["math"], **changes,
    })
    with patch.dict("os.environ", {"SEO_BASE": "https://example.com"}), \
            patch.object(seo_prerender, "sample_blocks", lambda problem_id, db: ""):
        return seo_prerender.problem_page_html(problem, None, SHELL)[0]


class PrerenderTests(unittest.TestCase):
    def test_a_page_has_one_canonical_that_is_its_own(self):
        self.assertEqual(re.findall(r'rel="canonical" href="([^"]*)"', page_for()), ["https://example.com/problems/7"])

    def test_the_shell_claims_no_address(self):
        self.assertNotIn('rel="canonical"', SHELL)
        self.assertNotIn('"og:url"', SHELL)

    def test_special_characters_in_a_problem_survive(self):
        # "<" becomes \u003c in the JSON, which re.sub refused as a bad escape.
        page = page_for(title = r"A \1 < B & \n", description = r"1 < n and \d </script> \g<0>")
        data = json.loads(re.search(r'ld\+json">(.*?)</script>', page, re.S).group(1))
        self.assertEqual(data["@graph"][0]["name"], r"A \1 < B & \n (UVa 100)")
        self.assertIn(r"<title>A \1 &lt; B &amp; \n - UVa 100", page)
        self.assertEqual(page.count("</head>"), 1)

    def test_tar_holds_every_file(self):
        output = io.BytesIO()
        seo_prerender.write_tar({"index.html": "首頁", "problems/7/index.html": "x"}, output)
        output.seek(0)
        with tarfile.open(fileobj = output) as archive:
            self.assertEqual(archive.getnames(), ["index.html", "problems/7/index.html"])
            self.assertEqual(archive.extractfile("index.html").read().decode(), "首頁")


if __name__ == "__main__":
    unittest.main()
