"""Sign in with Google: turns the code Google sends back into a verified identity.

The browser goes to Google and returns to /auth/google with a one-time code. The
frontend posts it here, and only this server, which holds the client secret, can
trade it for the person's identity.
"""

import logging
from dataclasses import dataclass

import jwt
import requests

from ..config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET

logger = logging.getLogger(__name__)

TOKEN_URL = "https://oauth2.googleapis.com/token"
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]


class GoogleLoginError(Exception):
    """A message that is safe to show the student."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen = True)
class GoogleIdentity:
    # Google's permanent id for the account. The email can change, this cannot.
    sub: str
    email: str
    # True when Google itself runs the mailbox (Gmail or a Workspace domain), so the
    # person signing in surely owns the address today. A Google account can also be
    # made with, say, an Outlook address, which was only checked once, back then.
    owns_mailbox: bool


def fetch_identity(code: str, code_verifier: str, redirect_uri: str) -> GoogleIdentity:
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise GoogleLoginError("Google sign in is not available right now.", 503)

    try:
        response = requests.post(
            TOKEN_URL,
            data = {
                "grant_type": "authorization_code",
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code": code,
                "code_verifier": code_verifier,
                # Google refuses the code unless this is the address it was sent to,
                # and it only sends codes to addresses registered in its console.
                "redirect_uri": redirect_uri,
            },
            timeout = 10,
        )
    except requests.RequestException as error:
        logger.error("Could not reach Google: %s", error)
        raise GoogleLoginError("We could not reach Google. Try again in a minute.", 503) from error

    if response.status_code != 200:
        # An old or reused code, or wrong settings on our side; the log tells which.
        logger.warning("Google refused a sign in code (%s): %s", response.status_code, response.text[:300])
        raise GoogleLoginError("Google sign in did not work. Please try again.")

    try:
        # The signature needs no check: the token came straight from Google over HTTPS,
        # not through the browser (OpenID Connect Core, 3.1.3.7).
        claims = jwt.decode(
            response.json()["id_token"],
            options = {
                "verify_signature": False,
                "verify_aud": True,
                "verify_iss": True,
                "verify_exp": True,
                "require": ["sub", "aud", "iss", "exp"],
            },
            audience = GOOGLE_CLIENT_ID,
            issuer = ISSUERS,
            leeway = 60,
        )
    except (ValueError, KeyError, TypeError, jwt.InvalidTokenError) as error:
        logger.error("Google sent an identity we cannot use: %r", error)
        raise GoogleLoginError("Google sign in did not work. Please try again.") from error

    email = str(claims.get("email") or "").strip().lower()
    if not email or claims.get("email_verified") is not True:
        raise GoogleLoginError("Your Google account has no verified email, so we cannot use it to sign in.")

    return GoogleIdentity(
        sub = str(claims["sub"]),
        email = email,
        owns_mailbox = email.endswith("@gmail.com") or bool(claims.get("hd")),
    )
