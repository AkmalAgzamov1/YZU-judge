from sqlalchemy import Boolean, Column, Integer, Text, DateTime, ForeignKey, Enum
from datetime import datetime
from ..database import Base

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(Integer, nullable = False, primary_key = True, autoincrement = True)

    status = Column(Enum("pending", "running", "memory_limit_exceeded","accepted", "wrong_answer", "time_limit_exceeded", "compilation_error", "runtime_error", "internal_error", "output_limit_exceeded", "presentation_error", name = "submission_status"), nullable = False, default = "pending")

    user_id = Column(Integer, ForeignKey("users.id"), nullable = False)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable = False)

    language = Column(Enum("python", "c_gcc", "c_msvc", "java8", "java11", "java", "cpp", name = "submission_language"), nullable = False)
    code = Column(Text, nullable = False)

    # Compiler messages, trimmed, when the verdict is compilation_error.
    compile_output = Column(Text, nullable = True)

    # What the student may see of a runtime_error: the whole message on a sample test, only
    # the exception and line on a hidden one (error_test_hidden). Empty in a mock exam,
    # like at the real CPE.
    error_output = Column(Text, nullable = True)
    error_test_hidden = Column(Boolean, nullable = False, default = False, server_default = "false")

    # Accepted here, but the output does not end with a newline, which UVa and the CPE reject.
    # Only lenient problems (strict_output false) can be accepted this way.
    missing_final_newline = Column(Boolean, nullable = False, default = False, server_default = "false")

    # Set when the submission was sent during a mock CPE exam.
    mock_exam_id = Column(Integer, ForeignKey("mock_exams.id"), nullable = True, index = True)

    created_at = Column(DateTime, default = datetime.utcnow, nullable = False)