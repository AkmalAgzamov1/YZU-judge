# YZU Judge

An online judge for practicing the **CPE** (Collegiate Programming Examination), made for students at Yuan Ze University and anyone else in Taiwan who has to pass it.

You get 299 real problems from past CPE exams, a judge that runs your Python, C/C++ or Java code against real test data, and timed mock exams that feel like the real thing.

**Live at [yzujudge.com](https://yzujudge.com).**

## Why I built this

At a lot of Taiwanese universities, passing the CPE is a graduation requirement. Depending on your department, you have to solve at least two problems in a single exam, or three across separate exams. Some students only find this out late, keep failing it, and end up staying for a fifth or even sixth year.

What surprised me most is how many freshmen and sophomores don't know what the CPE is at all. They don't know the format, what the problems look like, or how to prepare. The official site has the past exams, but it's not a place where you can actually practice: you read a PDF, write code somewhere, and hope it's right.

### Especially for international students

For international students it's even harder. Most of the information about the CPE spreads in Chinese: department announcements, senior students' advice, study groups, blog posts with solutions. If you don't read Chinese well, or you're not in those circles, it's easy to not even hear about the exam until it's suddenly a problem for your graduation.

On top of that, you're new to the country, the university and the whole system, and nobody sits you down and says "hey, you need to pass this, here's how." A lot of international students end up struggling with the CPE not because they can't code, but because nobody told them about it early enough.

That's a big part of why YZU Judge is in English first, with the interface also available in Chinese, Vietnamese, Russian and Indonesian, and why it tries to explain the exam itself, not just give you problems.

So I wanted one place where you can open a past CPE problem, read it, write your solution, press Submit, and know in a few seconds whether it passes. That's YZU Judge.

## How it grew

I started on September 19, 2026, and I wanted to really understand every layer, so I built the backend step by step:

- **Weeks 1–2:** the database, user accounts with login, and the basic pieces: problems, test cases and submissions.
- **Early October:** the scary part, running other people's code safely. Every submission runs inside a Docker container with no internet, no extra privileges, and hard limits on time, memory and processes. I spent a while fixing holes and memory bugs here.
- **Mid October:** Celery and Redis, so judging happens in the background and the site never freezes while code is running.
- **Late October:** the frontend, then everything that turns it into a real practice platform: the problem pages, the editor, mock exams, an admin panel, C++ support, and finally the import of all the past CPE exams.
- **November 1:** deployed it to [yzujudge.com](https://yzujudge.com) on a Linux server with Docker, HTTPS through Caddy, and automatic deploys on every push to `main`.
- **November:** email verification and password reset, the real CPE exam languages, search engine visibility, and the interface in Chinese, Vietnamese, Russian and Indonesian.
- **November 22–24:** the Learn section, test runs in the editor, and the full-screen exam simulation.

## What you can do on it

- **Know what's coming.** The home page counts down to the next CPE and shows the official "one star" list. Every one of the last 52 exams had exactly one problem from that list, so we group them by how likely they are to show up next time.
- **Learn the basics first.** The Learn section has 11 short lessons, from input and output to sorting, maps and recursion, plus a page of common mistakes that cost points. They are written in English and Traditional Chinese (the other interface languages show the English text), and most link to practice problems on the same topic.
- **Use it in your language.** Switch the interface between English, Chinese, Vietnamese, Russian and Indonesian from the globe button in the navbar.
- **Practice problems.** 299 problems from past CPE exams, sorted from easy to hard. You can filter by difficulty and by topic (math, strings, dp, graphs, and so on).
- **Read the statement your way.** Every problem has a short summary written for this site, plus a button that opens the official CPE PDF.
- **Submit in the same languages as the real CPE exam:** Python 3.9.6, C/C++ (MinGW GCC 6.3.0 or MSVC v140), and Java (AdoptOpenJDK 8 or 11). You see the verdict for each test: Accepted, Wrong Answer, Time Limit, Memory Limit, Runtime Error or Compilation Error.
- **Test code before you submit.** The test panel under the problem runs the visible samples, a random set of hidden tests, or any input you type. It uses the same sandbox as the real judge and never creates a submission or uses an attempt.
- **Practise in an exam window.** The Simulation button opens a problem, or a whole Mock CPE, in a full-screen exam-style workspace with a statement, editor, timer, output and a standard-input box. Esc or the red close button returns to the normal site (an Esc the editor uses for its own autocomplete doesn't count), your code is never replaced without asking, and closing the tab during a Mock CPE asks first. It is hidden on small screens.
- **Take a Mock CPE.** 38 real past exams, 3 hours each, with a timer and your results at the end. Topics and tags are hidden during the exam, so you have to figure out the approach yourself, just like in the real one.
- **Track your progress.** Your account page shows what you solved and your recent activity.
- **Avoid spoilers.** Topics are hidden behind a "Show topics" button, because sometimes knowing it's a DP problem is half the answer.
- **Get unstuck on easy and medium problems.** They have up to two hints that open one at a time, and a reference solution in Python and C++. The solution unlocks only after you've opened every hint and submitted at least once. Every reference solution passes our own judge on the real tests before it goes on the site, and none of it shows up during a Mock CPE.

## How it works

```mermaid
flowchart LR
    Browser -->|submit code| API[FastAPI]
    API -->|save as pending| DB[(PostgreSQL)]
    API -->|queue the job| Redis[(Redis)]
    Redis --> Worker[Celery worker]
    Worker -->|compile + run each test| Docker[Docker sandbox]
    Worker -->|verdicts| DB
    Browser -->|check status| API
```

1. You press Submit. The API saves the submission as *pending* and puts a job in the queue right away, so the page doesn't wait.
2. A Celery worker picks up the job. Interpreted code runs directly (Python in `python:3.9.6-slim`). Compiled languages build first in their own container: C/C++ (MinGW 6.3.0) in `gcc:6` (the same GCC 6 line the exam ships), C/C++ (MSVC v140) in a `clang` container in MSVC-compatibility mode, and Java with the real `adoptopenjdk` 8 / 11 images. Reference solutions still build with `gcc:13`.
3. Each test runs in a fresh, locked down container: no network, all Linux capabilities dropped, a non-root user, no swap, and limits on memory, processes, output and writable disk space. If your code runs too long, it gets stopped.
4. Your output is compared with the expected output, and the verdict for every test is saved. The page polls until the result is ready.

### Where the problems come from

The CPE publishes its past exams at [cpe.mcu.edu.tw](https://cpe.mcu.edu.tw/). An import script downloads each exam, its problems, the official test inputs and the official C++ solutions. It then runs those solutions to produce the expected outputs, so every test is checked against the CPE's own answers.

- **Difficulty** comes from how many people solved the problem in the real exam: easy if at least 30% solved it, medium if at least 3%, hard otherwise.
- **Skipped problems:** if the CPE site is missing a problem's test data, or the official solution doesn't work, we just skip that problem. No test data means nothing to judge against.
- **Samples:** the visible sample is the small one from the official statement, not the CPE's big test file. Its output comes from the official solution and is checked against the PDF. It is judged first, and the CPE's own tests still run after it.
- **Old C code:** a lot of older official solutions use `gets()`, which modern compilers removed. The importer adds a small replacement for it, so those problems still work.
- **Mock exams:** an exam only becomes a Mock CPE if all of its problems made it in.

## Running it locally

You'll need Python 3.11, Node.js, PostgreSQL, Redis and Docker.

**Backend**, in `backend/`. Create a `.env` file:

```env
SECRET_KEY=change-me
DATABASE_URL=postgresql://user:password@localhost:5432/yzu_judge
REDIS_URL=redis://localhost:6379/0
```

Without a `RESEND_API_KEY`, sign up and password reset codes are printed in the API's log instead of being emailed, so you can test accounts locally.

Then:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

In a second terminal, start the worker (`--pool=solo` is needed on Windows):

```bash
celery -A app.celery_app worker --pool=solo --loglevel=info
```

Import the past CPE exams, the one star problems the CPE site has no tests for (`scripts/extra_problems/` holds our own tests for them), and the statements:

```bash
python -m scripts.import_cpe
python -m scripts.extra_problems add
python -m scripts.cpe_content apply
python -m scripts.cpe_help apply
```

**Frontend**, in `frontend/`:

```bash
npm install --legacy-peer-deps
npm run dev
```

Then open http://localhost:5173.

## Deploying

YZU Judge is deployed and live at [yzujudge.com](https://yzujudge.com) since November 1, 2026, set up exactly as described below.

Everything runs on one Linux server with Docker: Postgres, Redis, the API, the judge worker, and Caddy, which serves the site, proxies `/api` and gets the HTTPS certificate. The worker starts the sandbox containers through the host's Docker, so the server should run nothing else.

1. Point the domain's DNS at the server, install Docker, clone the repository.
2. Copy `.env.production.example` to `.env` and fill it in (`openssl rand -hex 32` for the secrets).
3. On your own machine, `bash deploy/export_local.sh` packs the problems, tests and help into `deploy/out/`. Copy that folder to the server.
4. On the server, `bash deploy/import_on_server.sh` loads it and starts everything.
5. Add `deploy/backup.sh` to cron for daily backups. Fill in `BACKUP_S3_*` in `.env` and each day is also copied to a Cloudflare R2 bucket, so the backups survive losing the server. The script's header says how to restore.
6. Run `bash deploy/install_auto_deploy.sh` once.

After that, every push to `main` is live within about a minute: the server checks GitHub every minute, rebuilds, and re-applies the statements or hints when their JSON changed (`journalctl -u yzu-auto-deploy` shows what it did).

## What's next

- A real MSVC build for the MSVC option, if we ever add a Windows judge runner (today that option compiles with clang).
- Our own non-CPE problems, for people who want to warm up first

## Tech stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, CodeMirror
- **Backend:** FastAPI, SQLAlchemy, Alembic, PostgreSQL
- **Judging:** Celery, Redis, Docker
