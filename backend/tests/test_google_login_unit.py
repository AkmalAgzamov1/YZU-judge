"""Signing in with Google, on an in-memory SQLite database and without reaching Google.

Run from backend/: python -m unittest discover -s tests
"""

import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import jwt
import requests
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.email_code import EmailCode
from app.models.user import User
# Other tests load models with relationships to these; SQLAlchemy needs them all
# defined before it can set up any mapper.
from app.models import problem, submission, submission_result, testcase  # noqa: F401
from app.routers import users
from app.schemas.user import GoogleLogin, UserLogin
from app.security import decode_access_token, hash_password
from app.services import google_login
from app.services.google_login import GoogleIdentity, GoogleLoginError, fetch_identity

PASSWORD = "correct horse"
PASSWORD_HASH = hash_password(PASSWORD)
REQUEST = SimpleNamespace(client = SimpleNamespace(host = "203.0.113.7"))
DATA = GoogleLogin(code = "code", code_verifier = "verifier", redirect_uri = "https://yzujudge.com/auth/google")


class GoogleAccountTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine, tables = [User.__table__, EmailCode.__table__])
        self.db = sessionmaker(bind = engine)()
        self.addCleanup(self.db.close)

        limiter = patch.object(users, "hit")
        limiter.start()
        self.addCleanup(limiter.stop)

    def add_user(self, username, email, **fields):
        user = User(username = username, email = email, password_hash = PASSWORD_HASH, **{"email_verified": True, **fields})
        self.db.add(user)
        self.db.commit()
        return user

    def google(self, email, sub = "g-1", owns_mailbox = True):
        identity = GoogleIdentity(sub = sub, email = email, owns_mailbox = owns_mailbox)
        with patch.object(users, "fetch_identity", return_value = identity):
            token = users.google_login(DATA, REQUEST, self.db)["access_token"]
        return self.db.get(User, decode_access_token(token)["user_id"])

    def password_status(self, identifier):
        try:
            users.login(UserLogin(username = identifier, password = PASSWORD), REQUEST, self.db)
        except HTTPException as error:
            return error.status_code
        return 200

    def test_first_sign_in_creates_a_verified_account(self):
        user = self.google("aki.chan@gmail.com")
        self.assertEqual((user.username, user.email, user.google_sub), ("aki.chan", "aki.chan@gmail.com", "g-1"))
        self.assertTrue(user.email_verified)
        self.assertFalse(user.is_admin)
        self.assertEqual(self.password_status("aki.chan"), 401)

    def test_next_sign_in_finds_the_same_account_even_if_the_email_changed(self):
        first = self.google("aki@gmail.com")
        self.assertEqual(self.google("new@gmail.com").id, first.id)
        self.assertEqual(self.db.query(User).count(), 1)

    def test_links_an_existing_account_and_keeps_its_password(self):
        akmal = self.add_user("akmal", "Akmal@Gmail.com")
        self.assertEqual(self.google("akmal@gmail.com").id, akmal.id)
        self.assertEqual(self.password_status("akmal"), 200)

    def test_taken_username_gets_digits(self):
        self.add_user("Aki", "someone@else.com")
        self.assertRegex(self.google("aki@gmail.com").username, r"^aki\d{4}$")

    def test_usernames_follow_the_sign_up_rules(self):
        for number, local in enumerate(("a", "x" * 64, "a+b!c", "+++")):
            with self.subTest(local = local):
                name = self.google(f"{local}@gmail.com", sub = f"s{number}").username
                users.check_new_account(name, PASSWORD)

    def test_unverified_sign_up_loses_its_password_to_the_real_owner(self):
        squatter = self.add_user("victim", "victim@gmail.com", email_verified = False)
        self.assertEqual(self.google("victim@gmail.com").id, squatter.id)
        self.assertTrue(squatter.email_verified)
        self.assertEqual(self.password_status("victim"), 401)

    def test_address_google_does_not_run_cannot_open_an_existing_account(self):
        user = self.add_user("aki", "aki@outlook.com")
        with self.assertRaises(HTTPException) as caught:
            self.google("aki@outlook.com", owns_mailbox = False)
        self.assertEqual(caught.exception.status_code, 400)
        self.assertIsNone(user.google_sub)

    def test_account_linked_to_another_google_user_stays_theirs(self):
        self.google("aki@gmail.com", sub = "g-1")
        with self.assertRaises(HTTPException):
            self.google("aki@gmail.com", sub = "g-2")


class FetchIdentityTests(unittest.TestCase):
    def setUp(self):
        for name, value in (("GOOGLE_CLIENT_ID", "client"), ("GOOGLE_CLIENT_SECRET", "secret")):
            setting = patch.object(google_login, name, value)
            setting.start()
            self.addCleanup(setting.stop)
        google_login.logger.disabled = True
        self.addCleanup(setattr, google_login.logger, "disabled", False)

    def fetch(self, status = 200, **changes):
        claims = {
            "iss": "https://accounts.google.com", "aud": "client", "sub": "g-1", "exp": time.time() + 3600,
            "email": "Aki@Gmail.com", "email_verified": True, **changes,
        }
        token = jwt.encode(claims, "x" * 32, algorithm = "HS256")
        response = SimpleNamespace(status_code = status, text = "", json = lambda: {"id_token": token})
        with patch.object(google_login.requests, "post", return_value = response) as post:
            identity = fetch_identity("code", "verifier", "https://yzujudge.com/auth/google")
        self.sent = post.call_args.kwargs["data"]
        return identity

    def test_reads_the_identity(self):
        self.assertEqual(self.fetch(), GoogleIdentity("g-1", "aki@gmail.com", True))
        self.assertEqual(self.sent["code_verifier"], "verifier")

    def test_only_gmail_and_workspace_addresses_are_run_by_google(self):
        self.assertFalse(self.fetch(email = "aki@outlook.com").owns_mailbox)
        self.assertTrue(self.fetch(email = "s1@mail.yzu.edu.tw", hd = "mail.yzu.edu.tw").owns_mailbox)

    def test_refuses_bad_answers(self):
        for changes in (
            {"status": 400}, {"aud": "another-site"}, {"iss": "https://evil.example"},
            {"exp": time.time() - 3600}, {"email_verified": False}, {"email": ""},
        ):
            with self.subTest(changes = changes), self.assertRaises(GoogleLoginError):
                self.fetch(**changes)

    def test_says_so_when_google_is_down_or_not_set_up(self):
        with patch.object(google_login.requests, "post", side_effect = requests.ConnectionError()):
            with self.assertRaises(GoogleLoginError) as caught:
                fetch_identity("code", "verifier", "uri")
        self.assertEqual(caught.exception.status_code, 503)
        with patch.object(google_login, "GOOGLE_CLIENT_SECRET", ""), self.assertRaises(GoogleLoginError) as caught:
            fetch_identity("code", "verifier", "uri")
        self.assertEqual(caught.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
