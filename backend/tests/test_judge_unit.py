"""Judge logic with a fake runner, so these run in milliseconds without Docker.

Run from backend/: python -m unittest discover -s tests
"""

import unittest

from app.services.judge_service import judge_submission

TESTS = [
    {"id": 1, "input": "1 2\n", "output": "3\n"},
    {"id": 2, "input": "5 5\n", "output": "10\n"},
]


def fake_runner(outputs, calls):
    """Returns preset stdout per call and records what the judge passed in."""
    def run_code(code, input_data, time_limit_ms, memory_limit_mb, **options):
        calls.append(options)
        return {
            "stdout": outputs[len(calls) - 1],
            "stderr": "",
            "exit_code": 0,
            "timed_out": False,
            "is_oom": False,
            "time_taken_ms": 5,
            "memory_used_mb": 4,
        }
    return run_code


class PythonJudgeTests(unittest.TestCase):
    def test_accepted_without_compiling(self):
        calls = []
        result = judge_submission(fake_runner(["3\n", "10\n"], calls), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "accepted")
        self.assertEqual(calls, [{}, {}])

    def test_exact_output_is_accepted(self):
        result = judge_submission(fake_runner(["3\n", "10\n"], []), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "accepted")

    def test_missing_final_newline_is_a_presentation_error(self):
        # The A + B solution that printed `cout << a + b;` with no newline.
        calls = []
        result = judge_submission(fake_runner(["3", "10\n"], calls), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "presentation_error")
        self.assertEqual(result["results"][0]["verdict"], "presentation_error")
        self.assertEqual(len(calls), 1)

    def test_extra_blank_line_at_the_end_is_a_presentation_error(self):
        result = judge_submission(fake_runner(["3\n\n", "10\n"], []), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "presentation_error")

    def test_trailing_space_is_a_presentation_error(self):
        result = judge_submission(fake_runner(["3 \n", "10\n"], []), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "presentation_error")

    def test_windows_line_endings_are_not_a_presentation_error(self):
        result = judge_submission(fake_runner(["3\r\n", "10\r\n"], []), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "accepted")

    def test_expected_file_without_final_newline_still_accepts_a_correct_answer(self):
        tests = [{"id": 1, "input": "1 2\n", "output": "3"}]
        result = judge_submission(fake_runner(["3\n"], []), "code", tests, 1000, 64)
        self.assertEqual(result["verdict"], "accepted")

    def test_expected_output_without_final_newline_accepts_the_same_output(self):
        # UVa 10878 decodes a tape that may not end with a newline.
        tests = [{"id": 1, "input": "", "output": "3"}]
        result = judge_submission(fake_runner(["3"], []), "code", tests, 1000, 64)
        self.assertEqual(result["verdict"], "accepted")
        self.assertFalse(result["missing_final_newline"])

    def test_expected_output_without_final_newline_still_rejects_a_blank_line(self):
        tests = [{"id": 1, "input": "", "output": "3"}]
        result = judge_submission(fake_runner(["3\n\n"], []), "code", tests, 1000, 64)
        self.assertEqual(result["verdict"], "presentation_error")

    def test_lenient_problem_accepts_a_missing_final_newline_with_a_warning(self):
        # A + B is not a UVa problem, so it keeps the old behaviour.
        result = judge_submission(
            fake_runner(["3", "10\n"], []), "code", TESTS, 1000, 64, strict_output=False
        )
        self.assertEqual(result["verdict"], "accepted")
        self.assertTrue(result["missing_final_newline"])

    def test_lenient_problem_accepts_extra_blank_lines_at_the_end(self):
        result = judge_submission(
            fake_runner(["3\n\n\n", "10\n"], []), "code", TESTS, 1000, 64, strict_output=False
        )
        self.assertEqual(result["verdict"], "accepted")

    def test_lenient_problem_still_rejects_other_words(self):
        result = judge_submission(
            fake_runner(["4\n", "10\n"], []), "code", TESTS, 1000, 64, strict_output=False
        )
        self.assertEqual(result["verdict"], "wrong_answer")

    def test_different_words_are_still_wrong_answer(self):
        result = judge_submission(fake_runner(["4\n", "10\n"], []), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "wrong_answer")

    def test_split_or_merged_tokens_are_wrong_answer(self):
        tests = [{"id": 1, "input": "", "output": "1 2\n"}]
        result = judge_submission(fake_runner(["12\n"], []), "code", tests, 1000, 64)
        self.assertEqual(result["verdict"], "wrong_answer")

    def test_stops_at_first_wrong_answer(self):
        calls = []
        result = judge_submission(fake_runner(["4", "10"], calls), "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "wrong_answer")
        self.assertEqual(len(calls), 1)


    def test_output_limit_stops_judging(self):
        calls = []

        def run_code(code, input_data, time_limit_ms, memory_limit_mb, **options):
            calls.append(options)
            return {
                "stdout": "x",
                "stderr": "",
                "exit_code": 137,
                "timed_out": False,
                "is_oom": False,
                "output_limit_exceeded": True,
                "time_taken_ms": 5,
                "memory_used_mb": 4,
            }

        result = judge_submission(run_code, "code", TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "output_limit_exceeded")
        self.assertEqual(len(calls), 1)


class CompiledJudgeTests(unittest.TestCase):
    def test_compile_error_skips_every_test(self):
        calls = []
        result = judge_submission(
            fake_runner([], calls), "int main(", TESTS, 1000, 64,
            language="cpp",
            compile_code=lambda language, code: {"ok": False, "output": "error: expected ')'", "binary": None},
        )
        self.assertEqual(result["verdict"], "compilation_error")
        self.assertEqual(result["results"], [])
        self.assertIn("expected", result["compile_output"])
        self.assertEqual(calls, [])

    def test_compiles_once_and_runs_the_binary_on_every_test(self):
        calls, compiles = [], []

        def compile_code(language, code):
            compiles.append(language)
            return {"ok": True, "output": "", "binary": b"ELF"}

        result = judge_submission(
            fake_runner(["3\n", "10\n"], calls), "src", TESTS, 1000, 64,
            language="cpp", compile_code=compile_code,
        )
        self.assertEqual(result["verdict"], "accepted")
        self.assertEqual(compiles, ["cpp"])
        self.assertEqual(calls, [{"language": "cpp", "binary": b"ELF"}] * 2)

    def test_compiled_language_requires_a_compiler(self):
        with self.assertRaises(ValueError):
            judge_submission(fake_runner([], []), "src", TESTS, 1000, 64, language="cpp")


if __name__ == "__main__":
    unittest.main()


def crashing_runner(stderr, syntax_error = None):
    """A runner whose program exits with an error on the first test it runs."""
    def run_code(code, input_data, time_limit_ms, memory_limit_mb, **options):
        result = {
            "stdout": "",
            "stderr": stderr,
            "exit_code": 1,
            "timed_out": False,
            "is_oom": False,
            "time_taken_ms": 5,
            "memory_used_mb": 4,
        }
        if syntax_error is not None:
            result["syntax_error"] = syntax_error
        return result
    return run_code


TRACEBACK = (
    "Traceback (most recent call last):\n"
    '  File "<submission>", line 3, in <module>\n'
    "    n = int(input())\n"
    "ValueError: invalid literal for int() with base 10: '40 20'"
)
CODE = "import sys\n\nn = int(input())\nprint(n)\n"


class PythonErrorTests(unittest.TestCase):
    def test_syntax_error_is_a_compilation_error(self):
        message = '  File "<submission>", line 2\n    if x = 2:\n         ^\nSyntaxError: invalid syntax'
        result = judge_submission(crashing_runner("", message), CODE, TESTS, 1000, 64)
        self.assertEqual(result["verdict"], "compilation_error")
        self.assertEqual(result["compile_output"], message)
        self.assertEqual(result["results"], [])

    def test_sample_test_shows_the_whole_traceback(self):
        tests = [{**TESTS[0], "is_sample": True}]
        result = judge_submission(crashing_runner(TRACEBACK), CODE, tests, 1000, 64)
        self.assertEqual(result["verdict"], "runtime_error")
        self.assertEqual(result["error_output"], TRACEBACK)
        self.assertFalse(result["error_test_hidden"])

    def test_hidden_test_shows_only_the_exception_and_line(self):
        result = judge_submission(crashing_runner(TRACEBACK), CODE, TESTS, 1000, 64)
        self.assertEqual(result["error_output"], "ValueError (line 3)")
        self.assertTrue(result["error_test_hidden"])
        self.assertNotIn("40 20", result["error_output"])

    def test_hidden_summary_lets_nothing_chosen_by_the_code_out(self):
        forged = (
            "Traceback (most recent call last):\n"
            '  File "<submission>", line 4294967295, in <module>\n'
            "SecretInput40_20: boom"
        )
        result = judge_submission(crashing_runner(forged), CODE, TESTS, 1000, 64)
        self.assertEqual(result["error_output"], "Exception")

    def test_hidden_test_of_a_compiled_language_shows_nothing(self):
        result = judge_submission(crashing_runner("segfault"), CODE, TESTS, 1000, 64,
                                  language = "cpp", compile_code = lambda language, code: {"ok": True, "binary": b""})
        self.assertIsNone(result["error_output"])
