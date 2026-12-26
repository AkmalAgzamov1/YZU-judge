"""The admin's list of submissions, page by page, on an in-memory SQLite database.

Run from backend/: python -m unittest discover -s tests
"""

import unittest

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.submission import Submission
from app.models.user import User
# SQLAlchemy needs every related model defined before it can set up any mapper.
from app.models import cpe_paper, mock_exam, problem, submission_result, testcase  # noqa: F401
from app.routers.admin import get_submissions


class AdminSubmissionPageTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine, tables = [User.__table__, Submission.__table__])
        self.db = sessionmaker(bind = engine)()
        self.addCleanup(self.db.close)

        for user_id, name in ((1, "ana"), (2, "ben")):
            self.db.add(User(id = user_id, username = name, email = f"{name}@example.com", password_hash = "x"))
# SQLite has no ARRAY or JSONB, so only the columns the list reads.
        self.db.execute(text("CREATE TABLE problems (id INTEGER PRIMARY KEY, uva_id INTEGER, title TEXT)"))
        self.db.execute(text("INSERT INTO problems VALUES (1, 100, 'Sum')"))
        # Ids 1 to 7; ben sent 3 and 6.
        for number in range(1, 8):
            self.db.add(Submission(
                id = number, user_id = 2 if number % 3 == 0 else 1, problem_id = 1,
                language = "python", code = "", status = "accepted",
            ))
        self.db.commit()

    def page(self, page, user_id = None):
        result = get_submissions(user_id = user_id, page = page, limit = 3, current_user = None, db = self.db)
        return [submission.id for submission in result.submissions], result.total

    def test_pages_cover_everything_newest_first(self):
        self.assertEqual(self.page(1), ([7, 6, 5], 7))
        self.assertEqual(self.page(2), ([4, 3, 2], 7))
        self.assertEqual(self.page(3), ([1], 7))

    def test_a_page_past_the_end_is_empty_but_keeps_the_total(self):
        self.assertEqual(self.page(4), ([], 7))

    def test_one_user_has_their_own_pages_and_total(self):
        self.assertEqual(self.page(1, user_id = 2), ([6, 3], 2))
        self.assertEqual(self.page(2, user_id = 1), ([2, 1], 5))


if __name__ == "__main__":
    unittest.main()
