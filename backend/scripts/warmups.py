"""Our own warm-up problems, shown right after A + B.

They are not UVa problems, so they have no UVa number and stay lenient about
whitespace at the ends of the output. scripts/extra_problems/warmups.json holds
everything about them: statements, samples, hidden tests, hints and solutions,
with their translations. A problem is found again by its title, so changing a
title there adds a new problem.

A + B itself was added by hand. Only its translations are kept in a file,
scripts/extra_problems/a_plus_b.json, and `add` writes them too.

    # Run both solutions of every warm-up on all of its tests (needs Docker)
    venv/Scripts/python.exe -m scripts.warmups check

    # Add the warm-ups, or update their texts (safe to run again; tests that are
    # already there are left alone). `scripts.extra_problems add` does this too,
    # so a deploy that changes warmups.json runs it.
    venv/Scripts/python.exe -m scripts.warmups add
"""

import json
import sys
from pathlib import Path

WARMUPS_FILE = Path(__file__).resolve().parent / "extra_problems" / "warmups.json"
A_PLUS_B_FILE = WARMUPS_FILE.with_name("a_plus_b.json")

TIME_LIMIT_MS = 3000
MEMORY_LIMIT_MB = 256

# The easiest UVa problem comes right after the warm-ups.
FIRST_UVA_ID = 10055
FIRST_UVA_SORT_ORDER = 90


def load_warmups() -> list[dict]:
    return json.loads(WARMUPS_FILE.read_text(encoding = "utf-8"))


def load_a_plus_b() -> dict:
    return json.loads(A_PLUS_B_FILE.read_text(encoding = "utf-8"))


def check():
    # Lazy like in cpe_help.py: importing it connects to Docker.
    from app.services.docker_runner import compile_in_docker, run_code_in_docker
    from app.services.judge_service import judge_submission

    all_good = True
    for warmup in load_warmups():
        testcases = [
            {"id": index, **test} for index, test in enumerate(warmup["samples"] + warmup["tests"], 1)
        ]
        for language in ("python", "cpp"):
            result = judge_submission(
                run_code = run_code_in_docker,
                code = warmup[language],
                testcases = testcases,
                time_limit_ms = TIME_LIMIT_MS,
                memory_limit_mb = MEMORY_LIMIT_MB,
                language = language,
                compile_code = compile_in_docker,
                strict_output = False,
            )
            all_good = all_good and result["verdict"] == "accepted"
            print(f"{warmup['title']}, {language}: {result['verdict']} ({len(result['results'])} of {len(testcases)} tests)", flush = True)
    if not all_good:
        sys.exit(1)


def translate_a_plus_b(db):
    """Writes the translations of A + B, unless its English text is no longer the one they were made from."""
    from app.models.problem import Problem

    entry = load_a_plus_b()
    problem = db.query(Problem).filter(Problem.title == entry["title"], Problem.uva_id.is_(None)).first()
    if problem is None:
        return
    if problem.description.split() != entry["statement"].split():
        print("A + B: its statement changed, so its translations were left alone.")
        return
    problem.statement_translations = entry["translations"]


def add_to(db):
    """Adds or updates the warm-ups in this session. The caller commits."""
    from app.models.problem import Problem
    from app.models.testcase import TestCase
    from app.models.user import User
    from app.storage import save_file
    from app.topics import normalize_topics

    admin = db.query(User).filter(User.is_admin == True).order_by(User.id).first()
    if admin is None:
        sys.exit("No admin user found. Make one admin first; problems need an author.")

    added = updated = 0
    for warmup in load_warmups():
        problem = db.query(Problem).filter(Problem.title == warmup["title"], Problem.uva_id.is_(None)).first()
        if problem is None:
            problem = Problem(title = warmup["title"], created_by = admin.id, is_published = True)
            db.add(problem)
            added += 1
        else:
            updated += 1

        translations = warmup["translations"]
        problem.description = warmup["statement"]
        problem.statement_translations = {lang: text["statement"] for lang, text in translations.items()}
        problem.difficulty = "easy"
        problem.is_cpe = False
        problem.strict_output = False
        problem.sort_order = warmup["sort_order"]
        problem.topics = normalize_topics(warmup["topics"])
        problem.time_limit_ms = TIME_LIMIT_MS
        problem.memory_limit_mb = MEMORY_LIMIT_MB
        problem.hints = warmup["hints"]
        problem.solution_explanation = warmup["explanation"]
        problem.solution_python = warmup["python"]
        problem.solution_cpp = warmup["cpp"]
        problem.help_translations = {
            lang: {"hints": text["hints"], "explanation": text["explanation"]} for lang, text in translations.items()
        }
        db.flush()

        if db.query(TestCase).filter(TestCase.problem_id == problem.id).first() is not None:
            continue
        tests = [(test, order) for order, test in enumerate(warmup["samples"], 1)]
        tests += [(test, None) for test in warmup["tests"]]
        for test, sample_order in tests:
            testcase = TestCase(
                problem_id = problem.id, input_path = "", output_path = "",
                is_sample = sample_order is not None, sample_order = sample_order,
            )
            db.add(testcase)
            db.flush()
            testcase.input_path = save_file(problem.id, f"{testcase.id}_input.txt", test["input"])
            testcase.output_path = save_file(problem.id, f"{testcase.id}_output.txt", test["output"])

    first_uva = db.query(Problem).filter(Problem.uva_id == FIRST_UVA_ID).first()
    if first_uva is not None:
        first_uva.sort_order = FIRST_UVA_SORT_ORDER

    translate_a_plus_b(db)

    print(f"Warm-ups: {added} added, {updated} updated.")


def add():
    from app.database import SessionLocal
    from app.models.cpe_paper import CpePaper  # noqa: F401  # mapper registry
    from app.models.mock_exam import MockExam  # noqa: F401  # mapper registry
    from app.models.submission import Submission  # noqa: F401  # mapper registry

    db = SessionLocal()
    try:
        add_to(db)
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "check":
        check()
    elif command == "add":
        add()
    else:
        sys.exit(__doc__)
