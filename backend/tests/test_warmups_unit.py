"""The warm-up problems in scripts/extra_problems/warmups.json, without Docker.

Run from backend/: python -m unittest discover -s tests
"""

import contextlib
import io
import unittest
from unittest.mock import patch

from app.services.judge_service import compare_output
from app.topics import TOPICS
from scripts.warmups import FIRST_UVA_SORT_ORDER, load_a_plus_b, load_warmups

# A + B was added by hand with this sort_order.
A_PLUS_B_SORT_ORDER = 100
# Every site language except English.
TRANSLATED_LANGUAGES = {"zh", "vi", "ru", "id"}


def run_python(code: str, test_input: str) -> str:
    output = io.StringIO()
    with patch("sys.stdin", io.StringIO(test_input)), contextlib.redirect_stdout(output):
        exec(compile(code, "solution.py", "exec"), {"__name__": "__main__"})
    return output.getvalue()


class WarmupsTest(unittest.TestCase):
    def setUp(self):
        self.warmups = load_warmups()

    def test_python_solutions_pass_every_test(self):
        for warmup in self.warmups:
            for test in warmup["samples"] + warmup["tests"]:
                with self.subTest(title = warmup["title"], input = test["input"][:40]):
                    output = run_python(warmup["python"], test["input"])
                    self.assertEqual(compare_output(output, test["output"], strict = False), "accepted")

    def test_they_sit_between_a_plus_b_and_the_first_uva_problem(self):
        orders = [warmup["sort_order"] for warmup in self.warmups]
        self.assertEqual(orders, sorted(set(orders), reverse = True))
        self.assertLess(orders[0], A_PLUS_B_SORT_ORDER)
        self.assertGreater(orders[-1], FIRST_UVA_SORT_ORDER)

    def test_every_warmup_is_complete(self):
        self.assertEqual(len({warmup["title"] for warmup in self.warmups}), len(self.warmups))
        for warmup in self.warmups:
            with self.subTest(title = warmup["title"]):
                self.assertTrue(warmup["samples"] and warmup["tests"])
                self.assertLessEqual(set(warmup["topics"]), set(TOPICS))
                self.assertEqual(set(warmup["translations"]), TRANSLATED_LANGUAGES)
                for translation in warmup["translations"].values():
                    self.assertEqual(len(translation["hints"]), len(warmup["hints"]))
                    self.assertTrue(translation["statement"] and translation["explanation"])

    def test_a_plus_b_is_translated(self):
        self.assertEqual(set(load_a_plus_b()["translations"]), TRANSLATED_LANGUAGES)


if __name__ == "__main__":
    unittest.main()
