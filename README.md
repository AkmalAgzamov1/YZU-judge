<div align="center">

<img src="frontend/public/ibpi-favicon.svg" alt="YZU Judge logo" width="88">

# YZU Judge

An online judge for practicing the CPE, the Collegiate Programming Examination<br>
that many university students in Taiwan must pass to graduate.

**Used and sponsored by Yuan Ze University**

### It's live! Come try it at [yzujudge.com](https://yzujudge.com)

[![Live site](https://img.shields.io/badge/live-yzujudge.com-2f5bd3)](https://yzujudge.com)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232a?logo=react)
![Docker](https://img.shields.io/badge/Docker-2496ed?logo=docker&logoColor=white)

<img src="docs/images/demo.gif" alt="Solving A + B in C++, submitting it and getting an Accepted verdict" width="800">

</div>

## Features

- **Over 300 problems** from past CPE exams, filtered by difficulty and topic
- **Verdicts in seconds** for Python, C/C++ and Java, with time and memory for each test
- **38 mock exams** built from real papers: 7 problems, 3 hours
- **Star problem tracker** that shows which "one star" problems were asked recently and which are due again
- **Exam simulation** in a full-screen window modeled on the real exam software
- **Hints and solutions** for easy and medium problems, unlocked step by step
- **Short lessons** for beginners, in English and Traditional Chinese
- **Five interface languages:** English, Chinese, Vietnamese, Russian and Indonesian

| Problems | Exam simulation |
| :---: | :---: |
| ![Problem list with filters](docs/images/problems.png) | ![Full-screen exam simulation](docs/images/simulation.png) |

Each of the last 53 CPE exams had exactly one problem from the official "one star" list. The home page groups the list by when each problem was last asked:

<div align="center">
<img src="docs/images/star-problems.png" alt="One star problems grouped into due again, asked recently and never asked yet" width="800">
</div>

## How it works

```mermaid
flowchart LR
    Browser -->|submit code| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API -->|queue job| Redis[(Redis)]
    Redis --> Worker[Celery worker]
    Worker -->|run each test| Docker[Docker sandbox]
    Worker -->|verdicts| DB
```

Each test runs in a fresh container with no network, no Linux capabilities, a non-root user, and limits on time, memory, processes and output.

## Tech stack

| Part | Tools |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, CodeMirror |
| Backend | FastAPI, SQLAlchemy, Alembic, PostgreSQL |
| Judge | Celery, Redis, Docker |

## Getting started

You need Python 3.11, Node.js, PostgreSQL, Redis and Docker.

**1. Configure.** Create a database, then `backend/.env`:

```env
SECRET_KEY=change-me
DATABASE_URL=postgresql://user:password@localhost:5432/yzu_judge
REDIS_URL=redis://localhost:6379/0
```

**2. Start the API**, from `backend/`:

```bash
pip install -r requirements.txt
alembic upgrade head
python -m scripts.pull_judge_images
uvicorn app.main:app --reload
```

**3. Start the judge worker**, from `backend/` in a second terminal (`--pool=solo` is needed on Windows):

```bash
celery -A app.celery_app worker --pool=solo --loglevel=info
```

**4. Import the problems**, from `backend/`:

```bash
python -m scripts.import_cpe
python -m scripts.extra_problems add
python -m scripts.cpe_content apply
python -m scripts.cpe_help apply
```

**5. Start the frontend**, from `frontend/`, and open http://localhost:5173:

```bash
npm install --legacy-peer-deps
npm run dev
```

Without a `RESEND_API_KEY`, sign up codes are printed in the API log instead of being emailed.

To run the tests, use `python -m unittest discover -s tests` from `backend/`. To host your own copy, see [docs/deployment.md](docs/deployment.md).

## License

The code is released under the [MIT License](LICENSE).

The license does not cover the exam problems, their test data and official solutions, or the university's name, logo and photos. Those belong to their owners. Problems come from the [official CPE site](https://cpe.mcu.edu.tw/), and many were first published on UVa Online Judge. YZU Judge is a student project and is not affiliated with the CPE organizers.

---

Made by [Akmal Agzamov](https://github.com/AkmalAgzamov1), a student at Yuan Ze University, with help from [contributors](https://github.com/AkmalAgzamov1/YZU-judge/graphs/contributors).
