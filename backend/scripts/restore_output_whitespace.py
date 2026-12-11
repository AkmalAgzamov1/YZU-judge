"""Puts back the whitespace that older imports cut from expected outputs (safe to run again).

import_cpe, cpe_content and repair_test_inputs used to store the official output as
stdout.strip() + "\\n". That drops a final blank line (UVa 401 prints one after every
answer) and the spaces at the start of the first line. The judge compares strictly,
like UVa and the CPE, so the official solution and every correct answer got a
presentation error on those problems.

For every test of a CPE problem this runs the official solution again and, where the
stored output is exactly its output stripped, writes the output back as printed.
Any other difference is reported and left alone.

The statement samples also live in scripts/cpe_content.json, and `cpe_content apply`
copies them from there. Their corrected outputs are written to --samples-json, to be
copied into cpe_content.json so the next apply keeps them.

Run where Docker is available (the worker container on the server):

    python -m scripts.restore_output_whitespace --dry-run
    python -m scripts.restore_output_whitespace --samples-json /tmp/samples.json
"""

import argparse
import json
import sys
import urllib.error
from pathlib import Path

from app.database import SessionLocal
from app.models.cpe_paper import CpePaper  # noqa: F401  # mapper registry
from app.models.mock_exam import MockExam  # noqa: F401  # mapper registry
from app.models.problem import Problem
from app.models.submission import Submission  # noqa: F401  # mapper registry
from app.models.testcase import TestCase
from app.models.user import User  # noqa: F401  # mapper registry
from app.storage import read_file, resolve, write_file
from scripts.cpe_content import STATEMENT_SAMPLE_SUFFIX, official_sittings
from scripts.import_cpe import SITE, compile_official, fetch_text_file, run_official


def stripped(text: str) -> str:
    return text.strip() + "\n"


def official_solution(uva_id: int, sittings: dict) -> tuple[str, dict] | None:
    """The newest official solution that compiles: from the exam pages, then the problem page."""
    urls = [sitting.code_url for sitting in sittings.get(uva_id, []) if sitting.code_url]
    urls.append(f"{SITE}/cpe/problemPdf/{uva_id}.php")
    for url in urls:
        try:
            code, compiled = compile_official(fetch_text_file(url))
        except urllib.error.URLError:
            continue
        if compiled["ok"]:
            return code, compiled
    return None


def restore(db, problem: Problem, dry_run: bool, samples: dict, sittings: dict) -> tuple[int, list[str]]:
    """Returns (outputs restored, notes about tests left alone)."""
    tests = db.query(TestCase).filter(TestCase.problem_id == problem.id).order_by(TestCase.id).all()
    if not tests:
        return 0, []

    official = official_solution(problem.uva_id, sittings)
    if official is None:
        return 0, ["no official solution that downloads and compiles"]
    code, compiled = official

    restored, notes = 0, []
    for test in tests:
        result = run_official(code, compiled, read_file(test.input_path))
        if result["timed_out"] or result["is_oom"] or result["exit_code"] != 0:
            notes.append(f"test {test.id}: official solution failed (exit {result['exit_code']})")
            continue
        printed = result["stdout"].replace("\r\n", "\n")
        stored = read_file(test.output_path).replace("\r\n", "\n")
        if printed == stored or printed == stored + "\n" and not stored.endswith("\n"):
            continue
        if stored != stripped(printed):
            notes.append(f"test {test.id}: stored output differs from the official one in more than whitespace")
            continue
        restored += 1
        if STATEMENT_SAMPLE_SUFFIX in Path(test.input_path).name:
            samples[str(problem.uva_id)] = printed
        if not dry_run:
            write_file(str(resolve(test.output_path)), printed)
    return restored, notes


def main():
    parser = argparse.ArgumentParser(description = "Put back whitespace that older imports cut from expected outputs")
    parser.add_argument("--dry-run", action = "store_true", help = "report what would change, write nothing")
    parser.add_argument("--samples-json", help = "where to write the corrected statement samples, by UVa id")
    parser.add_argument("uva", nargs = "*", type = int, help = "only these UVa ids")
    args = parser.parse_args()

    sittings = official_sittings()
    db = SessionLocal()
    samples, total, problems, left_alone = {}, 0, 0, []
    try:
        query = db.query(Problem).filter(Problem.uva_id.isnot(None)).order_by(Problem.uva_id)
        if args.uva:
            query = query.filter(Problem.uva_id.in_(args.uva))
        for problem in query:
            restored, notes = restore(db, problem, args.dry_run, samples, sittings)
            if restored or notes:
                print(f"UVa {problem.uva_id:<6} {restored} outputs restored" + "".join(f"; {note}" for note in notes), flush = True)
            if restored:
                total += restored
                problems += 1
            if notes:
                left_alone.append(problem.uva_id)
    finally:
        db.close()

    if args.samples_json:
        Path(args.samples_json).write_text(json.dumps(samples, indent = 1, ensure_ascii = False), encoding = "utf-8")
    print(("Would restore" if args.dry_run else "Restored") + f" {total} outputs in {problems} problems."
          + (f" Left alone (see above): {left_alone}" if left_alone else ""))


if __name__ == "__main__":
    main()
