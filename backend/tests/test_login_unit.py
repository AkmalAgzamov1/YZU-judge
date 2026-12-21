"""Signing in with a username or an email, on an in-memory SQLite database.

Run from backend/: python -m unittest discover -s tests
"""

import unittest
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import LOGIN_LIMIT_PER_USERNAME_PER_MINUTE
from app.database import Base
from app.models.email_code import EmailCode
from app.models.user import User
# Other tests load models with relationships to these; SQLAlchemy needs them all
# defined before it can set up any mapper.
from app.models import problem, submission, submission_result, testcase  # noqa: F401
from app.routers import users
from app.schemas.user import UserLogin
from app.security import decode_access_token, hash_password

PASSWORD = "correct horse"
PASSWORD_HASH = hash_password(PASSWORD)
OTHER_PASSWORD = "battery staple"
OTHER_PASSWORD_HASH = hash_password(OTHER_PASSWORD)

REQUEST = SimpleNamespace(client = SimpleNamespace(host = "203.0.113.7"))


class LoginTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine, tables = [User.__table__, EmailCode.__table__])
        self.db = sessionmaker(bind = engine)()
        self.addCleanup(self.db.close)

        # Counts like the real limiter, without Redis.
        self.hits = Counter()
        self.keys = []
        limiter = patch.object(users, "hit", self.count_hit)
        limiter.start()
        self.addCleanup(limiter.stop)

        self.akmal = self.add_user("akmal", "s1131234@mail.yzu.edu.tw")

    def count_hit(self, key, limit, window_seconds, message):
        self.keys.append(key)
        self.hits[key] += 1
        if self.hits[key] > limit:
            raise HTTPException(status_code = 429, detail = message)

    def add_user(self, username, email, password_hash = PASSWORD_HASH, email_verified = True):
        user = User(username = username, email = email, password_hash = password_hash, email_verified = email_verified)
        self.db.add(user)
        self.db.commit()
        return user

    def login(self, identifier, password = PASSWORD):
        return users.login(UserLogin(username = identifier, password = password), REQUEST, self.db)

    def signed_in_id(self, identifier, password = PASSWORD):
        return decode_access_token(self.login(identifier, password)["access_token"])["user_id"]

    def refused(self, identifier, password = "wrong password"):
        with self.assertRaises(HTTPException) as caught:
            self.login(identifier, password)
        return caught.exception.status_code, caught.exception.detail

    def test_username_works(self):
        self.assertEqual(self.signed_in_id("akmal"), self.akmal.id)

    def test_username_still_has_to_match_exactly(self):
        self.assertEqual(self.refused("Akmal", PASSWORD)[0], 401)

    def test_email_works_in_any_case_and_with_spaces_around(self):
        for typed in ("s1131234@mail.yzu.edu.tw", "S1131234@Mail.YZU.edu.tw", "  s1131234@mail.yzu.edu.tw "):
            with self.subTest(typed = typed):
                self.assertEqual(self.signed_in_id(typed), self.akmal.id)

    def test_email_with_capitals_in_the_database_works(self):
        older = self.add_user("older", "Older@Mail.yzu.edu.tw")
        self.assertEqual(self.signed_in_id("older@mail.yzu.edu.tw"), older.id)

    def test_refusal_does_not_tell_whether_the_account_exists(self):
        expected = (401, "Wrong username, email or password")
        for typed in ("akmal", "s1131234@mail.yzu.edu.tw", "nobody", "nobody@mail.yzu.edu.tw"):
            with self.subTest(typed = typed):
                with patch.object(users, "verify_password_or_dummy", wraps = users.verify_password_or_dummy) as verify:
                    self.assertEqual(self.refused(typed), expected)
                verify.assert_called_once()

    def test_username_that_is_someone_elses_email_does_not_shadow_them(self):
        squatter = self.add_user("s1131234@mail.yzu.edu.tw", "squatter@gmail.com", OTHER_PASSWORD_HASH)
        self.assertEqual(self.signed_in_id("s1131234@mail.yzu.edu.tw"), self.akmal.id)
        self.assertEqual(self.refused("s1131234@mail.yzu.edu.tw", OTHER_PASSWORD)[0], 401)
        self.assertEqual(self.signed_in_id("squatter@gmail.com", OTHER_PASSWORD), squatter.id)

    def test_username_with_an_at_sign_works_when_no_email_matches(self):
        user = self.add_user("aki@home", "aki@gmail.com")
        self.assertEqual(self.signed_in_id("aki@home"), user.id)

    def test_username_and_email_share_one_limit(self):
        for number in range(LOGIN_LIMIT_PER_USERNAME_PER_MINUTE):
            typed = "akmal" if number % 2 else "s1131234@mail.yzu.edu.tw"
            self.assertEqual(self.refused(typed)[0], 401)
        self.assertIn(f"login-account:{self.akmal.id}", self.keys)
        # Even the right password has to wait now, whichever way it is typed.
        for typed in ("akmal", "s1131234@mail.yzu.edu.tw", " S1131234@mail.yzu.edu.tw"):
            with self.subTest(typed = typed):
                self.assertEqual(self.refused(typed, PASSWORD), (429, users.TOO_MANY))

    def test_limit_does_not_tell_whether_the_account_exists(self):
        def statuses(name):
            # Other spellings halfway through must not start a new count for either.
            spellings = [name] * LOGIN_LIMIT_PER_USERNAME_PER_MINUTE + [name.upper(), f" {name} "]
            return [self.refused(typed)[0] for typed in spellings]

        expected = [401] * LOGIN_LIMIT_PER_USERNAME_PER_MINUTE + [429, 429]
        self.assertEqual(statuses("akmal"), expected)
        self.assertEqual(statuses("nobody"), expected)
        self.add_user("other", "other@mail.yzu.edu.tw")
        self.assertEqual(statuses("other@mail.yzu.edu.tw"), expected)
        self.assertEqual(statuses("nobody@mail.yzu.edu.tw"), expected)

    def test_a_typed_number_is_not_an_account_id(self):
        self.refused("akmal")
        account_keys = set(self.keys)
        self.keys.clear()
        self.refused(str(self.akmal.id))
        self.assertEqual(account_keys & set(self.keys), {"login-ip:203.0.113.7"})

    def test_network_limit_comes_first(self):
        self.refused("akmal")
        self.assertEqual(self.keys[0], "login-ip:203.0.113.7")

    def test_unverified_email_gets_a_code_instead_of_a_token(self):
        self.add_user("fresh", "fresh@mail.yzu.edu.tw", email_verified = False)
        with patch.object(users.mailer, "send_verification_code") as send:
            for typed in ("fresh", "Fresh@mail.yzu.edu.tw"):
                with self.subTest(typed = typed):
                    status, detail = self.refused(typed, PASSWORD)
                    self.assertEqual(status, 403)
                    self.assertEqual(detail["code"], "email_not_verified")
                    self.assertEqual(detail["email"], "fresh@mail.yzu.edu.tw")
        # The second try comes within a minute, so only one email goes out.
        send.assert_called_once()

    def test_unverified_email_with_a_wrong_password_is_a_plain_refusal(self):
        self.add_user("fresh", "fresh@mail.yzu.edu.tw", email_verified = False)
        self.assertEqual(self.refused("fresh@mail.yzu.edu.tw")[0], 401)


if __name__ == "__main__":
    unittest.main()
