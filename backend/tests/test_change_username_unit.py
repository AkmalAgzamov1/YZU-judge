"""Changing the username, on an in-memory SQLite database.

Run from backend/: python -m unittest discover -s tests
"""

import unittest
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.user import User
# Other tests load models with relationships to these; SQLAlchemy needs them all
# defined before it can set up any mapper.
from app.models import problem, submission, submission_result, testcase  # noqa: F401
from app.routers import users
from app.schemas.user import UsernameChange


class ChangeUsernameTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine, tables = [User.__table__])
        self.db = sessionmaker(bind = engine)()
        self.addCleanup(self.db.close)

        limiter = patch.object(users, "hit")
        limiter.start()
        self.addCleanup(limiter.stop)

        self.aki = self.add_user("aki4821")
        self.add_user("Taken")

    def add_user(self, username):
        user = User(username = username, email = f"{username}@gmail.com", password_hash = "x", email_verified = True)
        self.db.add(user)
        self.db.commit()
        return user

    def rename(self, username):
        return users.change_username(UsernameChange(username = username), self.aki, self.db).username

    def test_new_name_is_saved_without_spaces_around(self):
        self.assertEqual(self.rename("  aki "), "aki")
        self.db.expire_all()
        self.assertEqual(self.aki.username, "aki")

    def test_only_the_case_can_change(self):
        self.assertEqual(self.rename("AKI4821"), "AKI4821")

    def test_refuses_bad_and_taken_names(self):
        for name in ("ab", "x" * 33, "two words", "a\u200bki", "taken", "TAKEN"):
            with self.subTest(name = name), self.assertRaises(HTTPException) as caught:
                self.rename(name)
            self.assertEqual(caught.exception.status_code, 400)
        self.assertEqual(self.aki.username, "aki4821")


if __name__ == "__main__":
    unittest.main()
