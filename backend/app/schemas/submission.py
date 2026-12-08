from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SubmissionCreate(BaseModel):
    problem_id: int
    language: Literal["python", "c_gcc", "c_msvc", "java8", "java11"]
    mock_exam_id: int | None = None
    code: Annotated[str, Field(max_length=65_536)]

    @field_validator("code")
    @classmethod
    def code_must_fit_argv(cls, code: str) -> str:
        if len(code.encode("utf-8")) > 65_536:
            raise ValueError("code must be at most 64 KiB when UTF-8 encoded")
        return code


class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    problem_id: int
    language: Literal["python", "c_gcc", "c_msvc", "java8", "java11", "java", "cpp"]
    code: str
    mock_exam_id: int | None = None
    # Compiler messages when the verdict is compilation_error.
    compile_output: str | None = None
    # The error when the verdict is runtime_error: the whole message on a sample test,
    # only the exception and line on a hidden one.
    error_output: str | None = None
    error_test_hidden: bool = False
    # Accepted, but UVa and the CPE would reject it for the missing newline at the end.
    missing_final_newline: bool = False
    status: Literal[
        "pending",
        "running",
        "memory_limit_exceeded",
        "accepted",
        "wrong_answer",
        "time_limit_exceeded",
        "compilation_error",
        "runtime_error",
        "internal_error",
        "output_limit_exceeded",
        "presentation_error"
    ]
    created_at: datetime

class SubmissionResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    submission_id: int
    test_case_id: int
    verdict: Literal[
        "accepted",
        "wrong_answer",
        "time_limit_exceeded",
        "memory_limit_exceeded",
        "runtime_error",
        "output_limit_exceeded",
        "presentation_error"
    ]
    time_taken_ms: int
    memory_used_mb: int | None
