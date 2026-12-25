"""Problems that accept the lines of an answer in any order, such as UVa 1657."""

import unittest

from app.services.judge_service import judge_submission, output_normalizer, run_tests, sort_counted_groups

EXPECTED = "3\n2 5\n3 6\n3 10\n0\n1\n1 2\n"
TESTS = [{"id": 1, "input": "10 4\n", "output": EXPECTED}]


def judge(stdout, uva_id = 1657, judge_function = judge_submission):
    def run_code(**options):
        return {"stdout": stdout, "stderr": "", "exit_code": 0, "timed_out": False, "time_taken_ms": 5}

    return judge_function(run_code, "code", TESTS, 1000, 64, normalize_output = output_normalizer(uva_id))["verdict"]


class AnyOrderTests(unittest.TestCase):
    def test_same_order_is_accepted(self):
        self.assertEqual(judge(EXPECTED), "accepted")

    def test_another_order_is_accepted(self):
        self.assertEqual(judge("3\n3 10\n2 5\n3 6\n0\n1\n1 2\n"), "accepted")

    def test_test_runs_accept_another_order_too(self):
        self.assertEqual(judge("3\n3 10\n2 5\n3 6\n0\n1\n1 2\n", judge_function = run_tests), "accepted")

    def test_other_problems_still_need_the_exact_order(self):
        self.assertIsNone(output_normalizer(None))
        self.assertEqual(judge("3\n3 10\n2 5\n3 6\n0\n1\n1 2\n", uva_id = 100), "wrong_answer")

    def test_a_wrong_missing_or_repeated_pair_is_wrong(self):
        for stdout in (
            "3\n2 5\n3 6\n3 11\n0\n1\n1 2\n",
            "2\n2 5\n3 6\n0\n1\n1 2\n",
            "3\n2 5\n2 5\n3 10\n0\n1\n1 2\n",
        ):
            self.assertEqual(judge(stdout), "wrong_answer")

    def test_a_pair_cannot_move_to_another_data_set(self):
        self.assertEqual(judge("3\n1 2\n3 6\n3 10\n0\n1\n2 5\n"), "wrong_answer")

    def test_whitespace_rules_stay_the_same(self):
        self.assertEqual(judge("3\n3 10\n2 5\n3 6\n0\n1\n1 2"), "presentation_error")
        self.assertEqual(judge("3\r\n3 10\r\n2 5\r\n3 6\r\n0\r\n1\r\n1 2\r\n"), "accepted")

    def test_output_of_another_shape_is_left_alone(self):
        for text in ("", "hello\n", "5\n1 2\n", "2\n1 2\n\n", "9" * 5000 + "\n", "-1\n", "²\n"):
            self.assertEqual(sort_counted_groups(text), text)


if __name__ == "__main__":
    unittest.main()
