from fastapi import FastAPI
from .routers import problems, users, testcases, submissions, cpe_papers, mock_exams, problem_help, admin, runs, messages
from fastapi.middleware.cors import CORSMiddleware
from .config import API_DOCS, CORS_ORIGINS

app = FastAPI(
    docs_url = "/docs" if API_DOCS else None,
    redoc_url = "/redoc" if API_DOCS else None,
    openapi_url = "/openapi.json" if API_DOCS else None,
)

app.include_router(submissions.router)
app.include_router(runs.router)
app.include_router(testcases.router)
app.include_router(problems.router)
app.include_router(users.router)
app.include_router(cpe_papers.router)
app.include_router(mock_exams.router)
app.include_router(problem_help.router)
app.include_router(admin.router)
app.include_router(messages.router)
app.include_router(messages.admin_router)

origins = CORS_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "Aki Chan!"}



