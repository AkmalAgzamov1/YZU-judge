"""Problems the CPE site has no official tests for, with tests we made ourselves.

Every problem here is on the CPE one star list but never got test files on
cpe.mcu.edu.tw, so scripts/import_cpe.py skips it. For each one,
scripts/extra_problems/<uva>/ holds our own solution in Python and C++ and the
test files (NN.in / NN.out) that `build` generates. Statements, samples and
topics come from cpe_content.json like every other CPE problem.

    # Make the tests and check them (needs Docker). Every input is run through
    # our two solutions and through every accepted solution saved under
    # import_cache/extra/online/<source>/<uva>.cpp; a test is written only when
    # all of them print exactly the same output.
    venv/Scripts/python.exe -m scripts.extra_problems build [UVA ...]

    # Add the problems with their tests to the database (safe to run again;
    # problems that already have tests are left alone). Then run
    # `scripts.cpe_content apply` for statements and samples. Also adds our own
    # warm-ups, see scripts/warmups.py.
    venv/Scripts/python.exe -m scripts.extra_problems add
"""

import json
import random
import string
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "extra_problems"
ONLINE_DIR = Path(__file__).resolve().parent.parent / "import_cache" / "extra" / "online"
CONTENT_FILE = Path(__file__).resolve().parent / "cpe_content.json"

TIME_LIMIT_MS = 3000
MEMORY_LIMIT_MB = 256
# Generous limits while checking, so a slow but correct solution is not mistaken for a wrong one.
CHECK_TIME_LIMIT_MS = 10_000
CHECK_MEMORY_LIMIT_MB = 512

CPE_PDF = "https://cpe.mcu.edu.tw/cpe/problemPdf/{uva}.pdf"
UVA_PDF = "https://onlinejudge.org/external/{volume}/{uva}.pdf"

# is_cpe: the problem was set at a past CPE (the dates are in frontend/src/lib/nextCpe.ts).
# cpe_pdf: the CPE site has the statement; otherwise it links to UVa's copy.
PROBLEMS = {
    272: {"title": "TeX Quotes", "is_cpe": False, "cpe_pdf": True},
    10008: {"title": "What's Cryptanalysis?", "is_cpe": True, "cpe_pdf": True},
    10019: {"title": "Funny Encryption Method", "is_cpe": False, "cpe_pdf": True},
    10041: {"title": "Vito's Family", "is_cpe": True, "cpe_pdf": False},
    10055: {"title": "Hashmat the Brave Warrior", "is_cpe": False, "cpe_pdf": False},
    10057: {"title": "A mid-summer night's dream", "is_cpe": False, "cpe_pdf": False},
    10093: {"title": "An Easy Problem!", "is_cpe": True, "cpe_pdf": False},
    10170: {"title": "The Hotel with Infinite Rooms", "is_cpe": False, "cpe_pdf": True},
    10193: {"title": "All You Need Is Love", "is_cpe": False, "cpe_pdf": True},
    10812: {"title": "Beat the Spread!", "is_cpe": False, "cpe_pdf": False},
    10908: {"title": "Largest Square", "is_cpe": True, "cpe_pdf": True},
    10929: {"title": "You can say 11", "is_cpe": False, "cpe_pdf": True},
    11005: {"title": "Cheapest Base", "is_cpe": True, "cpe_pdf": True},
    11150: {"title": "Cola", "is_cpe": False, "cpe_pdf": False},
}


def pdf_url(uva: int) -> str:
    if PROBLEMS[uva]["cpe_pdf"]:
        return CPE_PDF.format(uva = uva)
    return UVA_PDF.format(volume = uva // 100, uva = uva)


# ------------------------------------------------------------------ test inputs
#
# Each generator returns the inputs of a problem's hidden tests: hand-picked edge
# cases first, then random and large ones. random.Random(uva) keeps them the same
# on every run.

def lines(*rows) -> str:
    return "\n".join(str(row) for row in rows) + "\n"


def tex_quotes(rng):
    edge = (
        '"\n'
        'still inside"\n'
        '""\n'
        '\n'
        '   \n'
        '"a" "b" "c" "d"\n'
        "Already ``TeX'' quotes and `single' ones stay as they are.\n"
        '\t"tab before" and after\t\n'
        'A quote at the end "\n'
        '" and one at the start.\n'
        'No quotes on this line at all.\n'
        '"""" four in a row\n'
        "\\backslash and 'apostrophes' and `backquotes`\n"
    )

    def text(line_count, width):
        alphabet = string.ascii_letters + string.digits + " .,;:!?-()'`\\\t"
        rows = []
        for _ in range(line_count):
            row = "".join(rng.choice(alphabet) if rng.random() > 0.06 else '"' for _ in range(rng.randint(0, width)))
            rows.append(row)
        joined = "\n".join(rows)
        if joined.count('"') % 2:
            joined += ' "'
        return joined + "\n"

    return [edge, text(300, 80), text(6000, 120)]


def cryptanalysis(rng):
    edge_rows = [
        "",
        "   ",
        "1234567890 !@#$%^&*()",
        "The quick brown fox jumps over the lazy dog",
        "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG",
        "zzZZ yyYY",
        "\tTabs\tand  double  spaces\t",
        "a",
    ]
    edge = lines(len(edge_rows), *edge_rows)
    # Every letter appears exactly the same number of times: order falls back to A to Z.
    letters = list(string.ascii_letters)
    rng.shuffle(letters)
    ties = lines(2, "".join(letters), "".join(reversed(letters)))

    def text(line_count, width):
        alphabet = string.ascii_letters * 2 + string.digits + string.punctuation + "    "
        rows = ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, width))) for _ in range(line_count)]
        # A skewed alphabet gives counts that differ and counts that tie.
        rows += ["".join(rng.choice("eEtTaAoOiInN ") for _ in range(rng.randint(0, width))) for _ in range(line_count // 4)]
        rng.shuffle(rows)
        return lines(len(rows), *rows)

    return [edge, ties, text(100, 60), text(2000, 400)]


def funny_encryption(rng):
    edge_values = [1, 2, 9, 10, 15, 16, 99, 100, 255, 256, 1000, 1023, 1024, 4095, 4096, 7777, 8191, 8888, 9999]
    edge = lines(len(edge_values), *edge_values)
    many = [rng.randint(1, 9999) for _ in range(1000)]
    small = [rng.randint(1, 99) for _ in range(500)]
    return [edge, lines(1000, *many), lines(500, *small)]


def vitos_family(rng):
    def case(streets):
        return f"{len(streets)} " + " ".join(map(str, streets))

    edge_cases = [
        [5],
        [1, 29999],
        [7, 7],
        [3, 3, 3, 3],
        [1, 2],
        [10, 1, 5],
        [29999] * 499,
        [1] * 249 + [29999] * 250,
        list(range(1, 500)),
        [2, 4, 6, 8],
    ]
    edge = lines(len(edge_cases), *(case(c) for c in edge_cases))

    def random_cases(count, max_r):
        cases = []
        for _ in range(count):
            r = rng.randint(1, max_r)
            high = rng.choice([10, 100, 29999])
            cases.append(case([rng.randint(1, high) for _ in range(r)]))
        return lines(count, *cases)

    return [edge, random_cases(300, 20), random_cases(300, 499)]


def hashmat(rng):
    top = 2 ** 32
    edge_pairs = [
        (0, 0), (0, top), (top, 0), (top, top), (1, 2), (2, 1),
        (10, 12), (14, 10), (top - 1, top), (2 ** 31, 2 ** 31 - 1), (123456789, 4000000000),
    ]
    edge = lines(*(f"{a} {b}" for a, b in edge_pairs))
    small = [f"{rng.randint(0, 1000)} {rng.randint(0, 1000)}" for _ in range(5000)]
    large = [f"{rng.randint(0, top)} {rng.randint(0, top)}" for _ in range(20000)]
    return [edge, lines(*small), lines(*large)]


def midsummer(rng):
    def block(numbers):
        return lines(len(numbers), *numbers)

    edge_blocks = [
        [10, 10],
        [1, 2, 2, 4],
        [0],
        [65535],
        [0, 65535],
        [5, 5, 5, 5, 5],
        [1, 3],
        [1, 1, 3, 3],
        [1, 2, 3],
        [7, 1, 7, 1, 7, 1],
        [0, 0, 65535, 65535],
        [4, 4, 9, 9, 9, 4],
    ]
    edge = "".join(block(b) for b in edge_blocks)

    def random_blocks(count, max_n, high):
        return "".join(block([rng.randint(0, high) for _ in range(rng.randint(1, max_n))]) for _ in range(count))

    big = "".join(block([rng.randint(0, 65535) for _ in range(n)]) for n in (200000, 99999, 50000))
    return [edge, random_blocks(500, 30, 20), random_blocks(200, 1000, 65535), big]


DIGITS_62 = string.digits + string.ascii_uppercase + string.ascii_lowercase


def easy_problem(rng):
    edge = lines(
        "0", "1", "+0", "-1", "+5", "-A", "A", "Z", "a", "y", "z", "10", "11", "1z", "zz", "zy",
        "00", "007", "-0", "Hello", "abcXYZ123", "9", "8", "100000000000000000000",
    )

    def word(max_length):
        base = rng.randint(2, 62)
        digits = DIGITS_62[:base]
        body = "".join(rng.choice(digits) for _ in range(rng.randint(1, max_length)))
        sign = rng.choice(["", "", "", "+", "-"])
        return sign + body

    return [edge, lines(*(word(30) for _ in range(3000))), lines(*(word(5000) for _ in range(200)))]


def hotel(rng):
    def last_day(s, k):
        return (k * (k + 1) - (s - 1) * s) // 2

    limit = 10 ** 15 - 1
    pairs = [(1, 1), (10000, 1), (10000, 10000), (10000, 10001), (1, 6), (3, 10), (3, 14), (1, limit), (10000, limit)]
    # Days right at the end of a group's stay and right after it.
    for s, k in [(1, 1), (1, 2), (5, 9), (100, 1000), (9999, 20000), (1, 44721358), (2, 44721350)]:
        end = last_day(s, k)
        pairs += [(s, end), (s, end + 1)]
    edge = lines(*(f"{s} {d}" for s, d in pairs if 1 <= d <= limit))

    small = [f"{rng.randint(1, 100)} {rng.randint(1, 10 ** 6)}" for _ in range(1000)]
    medium = [f"{rng.randint(1, 10000)} {rng.randint(1, 10 ** 12)}" for _ in range(300)]
    medium += [f"{rng.randint(1, 10000)} {rng.randint(10 ** 14, limit)}" for _ in range(10)]
    rng.shuffle(medium)
    return [edge, lines(*small), lines(*medium)]


def love(rng):
    def binary(value):
        return bin(value)[2:]

    top = 2 ** 30 - 1
    edge_pairs = [
        (2, 2), (3, 2), (2, 3), (3, 3), (top, top), (top, 2), (2 ** 29, 2), (2 ** 29, 3),
        (top, 3), (top - 1, 2), (1073741789, 1073741783), (6, 9), (10, 21), (512, 1023), (1023, 341),
    ]
    edge = lines(len(edge_pairs), *(f"{binary(a)}\n{binary(b)}" for a, b in edge_pairs))

    def random_pairs(count, high):
        pairs = []
        for _ in range(count):
            a, b = rng.randint(2, high), rng.randint(2, high)
            if rng.random() < 0.3:
                # Share a factor on purpose, or the answer is almost always "not".
                factor = rng.randint(2, 50)
                a, b = max(2, a // factor) * factor, max(2, b // factor) * factor
                a, b = min(a, top), min(b, top)
            pairs.append(f"{binary(a)}\n{binary(b)}")
        return lines(count, *pairs)

    return [edge, random_pairs(3000, 1000), random_pairs(9999, top)]


def beat_the_spread(rng):
    edge_pairs = [
        (40, 20), (20, 40), (0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (5, 5), (5, 6), (6, 5), (7, 4),
        (10 ** 9, 10 ** 9), (10 ** 9, 0), (10 ** 9, 1), (999999999, 999999999), (10 ** 9 - 1, 10 ** 9),
    ]
    edge = lines(len(edge_pairs), *(f"{s} {d}" for s, d in edge_pairs))
    small = [f"{rng.randint(0, 50)} {rng.randint(0, 50)}" for _ in range(3000)]
    large = []
    for _ in range(5000):
        a, b = rng.randint(0, 5 * 10 ** 8), rng.randint(0, 5 * 10 ** 8)
        s, d = (a + b, abs(a - b)) if rng.random() < 0.6 else (rng.randint(0, 10 ** 9), rng.randint(0, 10 ** 9))
        large.append(f"{s} {d}")
    return [edge, lines(len(small), *small), lines(len(large), *large)]


def largest_square(rng):
    def case(grid, queries):
        return lines(f"{len(grid)} {len(grid[0])} {len(queries)}", *grid, *(f"{r} {c}" for r, c in queries))

    def blocks(m, n, letters, count):
        grid = [[rng.choice(letters) for _ in range(n)] for _ in range(m)]
        for _ in range(count):
            size = rng.randint(1, max(1, min(m, n)))
            top, left = rng.randint(0, m - size), rng.randint(0, n - size)
            letter = rng.choice(letters)
            for i in range(top, top + size):
                for j in range(left, left + size):
                    grid[i][j] = letter
        return ["".join(row) for row in grid]

    def random_queries(grid, count):
        return [(rng.randrange(len(grid)), rng.randrange(len(grid[0]))) for _ in range(count)]

    sample = [
        "abbbaaaaaa", "abbbaaaaaa", "abbbaaaaaa", "aaaaaaaaaa", "aaaaaaaaaa", "aaccaaaaaa", "aaccaaaaaa",
    ]
    uniform = ["a" * 100] * 100
    with_dot = [row[:] for row in uniform]
    with_dot[49] = "a" * 60 + "b" + "a" * 39
    edge_cases = [
        case(["x"], [(0, 0)]),
        case(["abcde"], [(0, 0), (0, 2), (0, 4)]),
        case(["a", "a", "a"], [(1, 0)]),
        case(sample, [(1, 2), (2, 4), (4, 6), (5, 2), (0, 0), (6, 9), (3, 5), (3, 4)]),
        case(uniform, [(49, 49), (50, 50), (49, 50), (0, 0), (99, 99), (0, 99), (10, 20), (60, 30)]),
        case(with_dot, [(49, 49), (49, 59), (49, 60), (49, 61), (30, 30), (80, 80)]),
        case(["aaa", "aba", "aaa"], [(1, 1), (0, 1), (1, 0)]),
        case(["aaaaa", "aaaaa", "aaaaa", "aaaab", "aaaaa"], [(2, 2), (1, 1), (2, 1)]),
    ]
    edge = lines(len(edge_cases)) + "".join(edge_cases)

    def random_test(count, max_side, letters, block_count):
        cases = []
        for _ in range(count):
            m, n = rng.randint(1, max_side), rng.randint(1, max_side)
            grid = blocks(m, n, letters, block_count)
            cases.append(case(grid, random_queries(grid, rng.randint(1, 20))))
        return lines(count) + "".join(cases)

    return [edge, random_test(20, 15, "ab", 6), random_test(20, 100, "abc", 25), random_test(20, 100, "xy", 60)]


def say_eleven(rng):
    def number(length, multiple):
        if length <= 2 and multiple:
            return str(11 * rng.randint(1, 9))
        value = rng.randint(10 ** (length - 1), 10 ** length - 1)
        if multiple:
            value -= value % 11
            if value < 10 ** (length - 1):
                value += 11
        elif value % 11 == 0:
            value += 1
        return str(value)

    edge = lines(
        "1", "10", "11", "22", "99", "100", "110", "121", "1001", "1000000000000000000001", "9" * 1000,
        "1" + "0" * 999, "11" * 500, "1" * 1000, "1" * 999, "10" * 500, "9" * 999 + "8", "0",
    )
    many = [number(rng.randint(1, 30), rng.random() < 0.5) for _ in range(2000)]
    long = [number(rng.randint(900, 1000), rng.random() < 0.5) for _ in range(500)]
    return [edge, lines(*many, "0"), lines(*long, "0")]


def cheapest_base(rng):
    def case(costs, numbers):
        rows = [" ".join(map(str, costs[i:i + 9])) for i in range(0, 36, 9)]
        return lines(*rows, len(numbers), *numbers)

    edge_numbers = [0, 1, 2, 35, 36, 37, 100, 1295, 1296, 2000000000, 1999999999, 1000000000]
    expensive_zero = [128] + [1] * 35
    ascending = list(range(1, 37))
    descending = list(range(128, 92, -1))
    edge = lines(4) + "".join(
        case(costs, edge_numbers) for costs in ([1] * 36, expensive_zero, ascending, descending)
    )

    def random_test(count, query_count, high):
        cases = []
        for _ in range(count):
            spread = rng.choice([3, 20, 128])
            costs = [rng.randint(1, spread) for _ in range(36)]
            cases.append(case(costs, [rng.randint(0, high) for _ in range(query_count)]))
        return lines(count) + "".join(cases)

    return [edge, random_test(24, 30, 1000), random_test(24, 300, 2000000000)]


def cola(rng):
    everything = list(range(1, 201))
    shuffled = everything[:]
    rng.shuffle(shuffled)
    return [lines(1, 2, 3, 200), lines(*everything), lines(*shuffled, *shuffled)]


GENERATORS = {
    272: tex_quotes,
    10008: cryptanalysis,
    10019: funny_encryption,
    10041: vitos_family,
    10055: hashmat,
    10057: midsummer,
    10093: easy_problem,
    10170: hotel,
    10193: love,
    10812: beat_the_spread,
    10908: largest_square,
    10929: say_eleven,
    11005: cheapest_base,
    11150: cola,
}


# ------------------------------------------------------------------- building

def solutions_for(uva: int) -> list[tuple[str, str, str]]:
    """(name, language, code) for our two solutions and every saved accepted solution."""
    folder = DATA_DIR / str(uva)
    found = [
        ("ours.cpp", "cpp", (folder / "solution.cpp").read_text(encoding = "utf-8")),
        ("ours.py", "python", (folder / "solution.py").read_text(encoding = "utf-8")),
    ]
    for path in sorted(ONLINE_DIR.glob(f"*/{uva}.cpp")):
        found.append((f"{path.parent.name}.cpp", "cpp", path.read_text(encoding = "utf-8-sig", errors = "replace")))
    return found


def run_all(solutions, test_input: str) -> dict[str, dict]:
    from app.services.docker_runner import run_code_in_docker

    results = {}
    for name, language, code, compiled in solutions:
        results[name] = run_code_in_docker(
            code, test_input, CHECK_TIME_LIMIT_MS, CHECK_MEMORY_LIMIT_MB,
            language = language, binary = compiled["binary"] if compiled else None,
        )
    return results


def agree(results: dict[str, dict]) -> tuple[str | None, list[str]]:
    """The output every solution printed, or None with the reasons they disagree."""
    problems = []
    for name, result in results.items():
        if result["timed_out"] or result["is_oom"] or result["exit_code"] != 0:
            problems.append(f"{name} failed (exit {result['exit_code']}, timed out {result['timed_out']})")
    reference = results["ours.cpp"]["stdout"]
    for name, result in results.items():
        if result["stdout"] != reference:
            same_words = result["stdout"].split() == reference.split()
            problems.append(f"{name} differs" + (" only in whitespace" if same_words else ""))
    return (None if problems else reference), problems


def build(uva_ids: list[int]):
    from scripts.import_cpe import compile_official

    content = json.loads(CONTENT_FILE.read_text(encoding = "utf-8"))
    all_good = True

    for uva in uva_ids or sorted(PROBLEMS):
        solutions = []
        for name, language, code in solutions_for(uva):
            if language == "cpp":
                code, compiled = compile_official(code)
                if not compiled["ok"]:
                    print(f"UVa {uva}: {name} does not compile, left out")
                    continue
            else:
                compiled = None
            solutions.append((name, language, code, compiled))
        names = ", ".join(name for name, *_ in solutions)
        print(f"\nUVa {uva}: {len(solutions)} solutions ({names})", flush = True)

        checks = []
        entry = content.get(str(uva))
        if entry and "sample_input" in entry:
            checks.append(("sample", entry["sample_input"], entry["sample_output"]))
        inputs = GENERATORS[uva](random.Random(uva))
        checks += [(f"{index:02d}", test_input, None) for index, test_input in enumerate(inputs, 1)]

        outputs = {}
        for label, test_input, expected in checks:
            results = run_all(solutions, test_input)
            output, problems = agree(results)
            if output is not None and expected is not None and output != expected:
                problems.append("the statement's sample output is different")
            slowest_python = results["ours.py"]["time_taken_ms"]
            if slowest_python > TIME_LIMIT_MS // 2:
                problems.append(f"ours.py took {slowest_python} ms, too close to the limit")
            size = f"{len(test_input) / 1024:.0f} KB"
            if problems:
                all_good = False
                print(f"  {label} ({size}): " + "; ".join(problems), flush = True)
            else:
                slowest = max(result["time_taken_ms"] for result in results.values())
                print(f"  {label} ({size}): all agree, slowest {slowest} ms, ours.py {slowest_python} ms", flush = True)
                if label != "sample":
                    outputs[label] = (test_input, output)

        if len(outputs) == len(inputs):
            folder = DATA_DIR / str(uva)
            for old in [*folder.glob("*.in"), *folder.glob("*.out")]:
                old.unlink()
            for label, (test_input, output) in outputs.items():
                (folder / f"{label}.in").write_bytes(test_input.encode("utf-8"))
                (folder / f"{label}.out").write_bytes(output.encode("utf-8"))
            print(f"  wrote {len(outputs)} tests")
        else:
            print("  tests not written")

    if not all_good:
        sys.exit(1)


# --------------------------------------------------------------------- adding

def add():
    from app.database import SessionLocal
    from app.models.cpe_paper import CpePaper  # noqa: F401  # mapper registry
    from app.models.mock_exam import MockExam  # noqa: F401  # mapper registry
    from app.models.problem import Problem
    from app.models.submission import Submission  # noqa: F401  # mapper registry
    from app.models.testcase import TestCase
    from app.models.user import User
    from app.storage import save_file
    from scripts import warmups

    db = SessionLocal()
    added, skipped = [], []
    try:
        admin = db.query(User).filter(User.is_admin == True).order_by(User.id).first()
        if admin is None:
            sys.exit("No admin user found. Make one admin first; problems need an author.")

        for uva, meta in sorted(PROBLEMS.items()):
            folder = DATA_DIR / str(uva)
            tests = sorted(folder.glob("*.in"))
            if not tests:
                skipped.append(f"{uva} (no tests yet)")
                continue

            problem = db.query(Problem).filter(Problem.uva_id == uva).first()
            if problem is not None and db.query(TestCase).filter(TestCase.problem_id == problem.id).first():
                skipped.append(f"{uva} (already there)")
                continue
            if problem is None:
                problem = Problem(
                    title = meta["title"],
                    uva_id = uva,
                    difficulty = "easy",
                    is_cpe = meta["is_cpe"],
                    topics = [],
                    created_by = admin.id,
                )
                db.add(problem)
            # cpe_content apply replaces this with the statement and keeps the link.
            problem.description = f"**[Read the official statement (PDF)]({pdf_url(uva)})**"
            problem.time_limit_ms = TIME_LIMIT_MS
            problem.memory_limit_mb = MEMORY_LIMIT_MB
            problem.is_published = True
            db.flush()

            for test in tests:
                testcase = TestCase(problem_id = problem.id, input_path = "", output_path = "", is_sample = False)
                db.add(testcase)
                db.flush()
                test_input = test.read_bytes().decode("utf-8")
                test_output = test.with_suffix(".out").read_bytes().decode("utf-8")
                testcase.input_path = save_file(problem.id, f"{testcase.id}_input.txt", test_input)
                testcase.output_path = save_file(problem.id, f"{testcase.id}_output.txt", test_output)
            added.append(str(uva))
        db.flush()
        warmups.add_to(db)
        db.commit()
    finally:
        db.close()

    print(f"Added {len(added)} problems: {', '.join(added) or 'none'}.")
    if skipped:
        print(f"Skipped: {', '.join(skipped)}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "build":
        build([int(value) for value in sys.argv[2:]])
    elif command == "add":
        add()
    else:
        sys.exit(__doc__)
