import logging
import secrets
import unicodedata

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from ..database import get_db
from ..models.user import User
from ..schemas.user import (
    CodeSent,
    EmailOnly,
    GoogleLogin,
    ResetPassword,
    Token,
    UserCreate,
    UserLogin,
    UserOut,
    UsernameChange,
    VerifyEmail,
)
from ..security import hash_password, verify_password_or_dummy, create_access_token
from ..config import (
    REGISTER_LIMIT_PER_HOUR,
    LOGIN_LIMIT_PER_IP_PER_MINUTE,
    LOGIN_LIMIT_PER_USERNAME_PER_MINUTE,
    EMAILS_PER_IP_PER_HOUR,
    EMAILS_PER_DAY_GLOBAL,
)
from ..rate_limit import client_ip, hit
from ..dependencies import get_current_user, get_token_payload
from ..services import mailer
from ..services.email_codes import RESET, VERIFY, CodeError, consume_code, issue_code
from ..services.google_login import GoogleIdentity, GoogleLoginError, fetch_identity


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix = "/users",
    tags = ["Users"]
)


USERNAME_MIN, USERNAME_MAX = 3, 32
PASSWORD_MIN, PASSWORD_MAX = 8, 128

# Stops one account from trying name after name to learn who is registered.
RENAMES_PER_MINUTE = 10

# The numbers themselves live in config.py so a school can raise them in .env.
# These are only the messages shown when a limit is reached.
TOO_MANY = "Too many attempts. Wait a minute and try again."
TOO_MANY_EMAILS = "Too many emails from your network. Try again in an hour."
EMAILS_DAY_FULL = (
    "The site has already sent its full quota of verification emails today. "
    "Please try again tomorrow, or sign in if you already have an account."
)

TOO_MANY_ACCOUNTS = "Too many new accounts from this network. Try again later."

EMAIL_FAILED = "We could not send the email right now. Try again in a minute."


def check_username(username: str) -> None:
    if not USERNAME_MIN <= len(username) <= USERNAME_MAX:
        raise HTTPException(status_code = 400, detail = f"Username must be {USERNAME_MIN} to {USERNAME_MAX} characters.")
    # Spaces and invisible characters make names that look like someone else's.
    if any(char.isspace() or unicodedata.category(char).startswith("C") for char in username):
        raise HTTPException(status_code = 400, detail = "Username cannot contain spaces or invisible characters.")


def check_new_account(username: str, password: str) -> None:
    check_username(username)
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        raise HTTPException(status_code = 400, detail = f"Password must be {PASSWORD_MIN} to {PASSWORD_MAX} characters.")


def _find_by_email(db, email: str) -> User | None:
    # Older accounts may have capitals in their email, so compare in lower case.
    return db.query(User).filter(func.lower(User.email) == email.strip().lower()).first()


def _find_for_login(db, identifier: str) -> User | None:
    """The account a username or an email belongs to."""
    # A username may look like an email, so the email's owner comes first. Otherwise
    # anyone could take a stranger's address as a username and keep them out.
    if "@" in identifier:
        by_email = _find_by_email(db, identifier)
        if by_email is not None:
            return by_email
    return db.query(User).filter(User.username == identifier).first()


def _token_response(user: User, auth_time: int | None = None) -> dict:
    """A new sign in starts a new session; a refresh passes the old auth_time on."""
    access_token = create_access_token({
        "user_id": user.id,
        "username": user.username,
        "tv": user.token_version,
    }, auth_time = auth_time)
    return {"access_token": access_token, "token_type": "bearer"}


def _count_email(request: Request) -> None:
    # Per network first, so a whole lab can ask for codes at once; then the daily
    # provider quota, which is the real ceiling because every code is one email.
    hit(f"email-codes:{client_ip(request)}", EMAILS_PER_IP_PER_HOUR, 3600, TOO_MANY_EMAILS)
    hit("email-codes:day", EMAILS_PER_DAY_GLOBAL, 86400, EMAILS_DAY_FULL)


def _send_code(db, user: User, purpose: str) -> None:
    """Raises CodeError (too soon, too many) or mailer.EmailNotSent."""
    code = issue_code(db, user, purpose)
    if purpose == VERIFY:
        mailer.send_verification_code(user.email, user.username, code)
    else:
        mailer.send_reset_code(user.email, user.username, code)


def _http_error(error: CodeError) -> HTTPException:
    return HTTPException(status_code = error.status_code, detail = error.message)


@router.post("/register", response_model = CodeSent)
def register(user: UserCreate, request: Request, db = Depends(get_db)):
    """Creates an unverified account and emails it a code. No token until it is verified."""
    hit(f"register:{client_ip(request)}", REGISTER_LIMIT_PER_HOUR, 3600, TOO_MANY_ACCOUNTS)

    username = user.username.strip()
    email = user.email.strip().lower()
    check_new_account(username, user.password)

    by_email = _find_by_email(db, email)
    if by_email is not None and by_email.email_verified:
        raise HTTPException(
            status_code = 400,
            detail = "An account with this email already exists. Sign in, or reset your password."
        )

    # Case insensitive, so nobody can sign up as "Admin" next to "admin".
    by_name = db.query(User).filter(func.lower(User.username) == username.lower()).first()
    if by_name is not None and by_name is not by_email:
        raise HTTPException(status_code = 400, detail = "That username is taken.")

    _count_email(request)

    # Nobody proved they own an unverified email, so signing up again simply takes it over.
    # That way a fake sign up cannot block the real owner.
    if by_email is not None:
        account = by_email
        account.username = username
        account.password_hash = hash_password(user.password)
    else:
        account = User(
            email = email,
            username = username,
            password_hash = hash_password(user.password),
            email_verified = False,
        )
        db.add(account)

    try:
        db.commit()
    except IntegrityError:
        # Two sign ups with the same name at the same moment: the second one lands here.
        db.rollback()
        raise HTTPException(status_code = 400, detail = "That username or email is already taken.")
    db.refresh(account)

    try:
        _send_code(db, account, VERIFY)
    except CodeError:
        pass  # A code went out moments ago; the verify page can ask for another.
    except mailer.EmailNotSent:
        raise HTTPException(status_code = 503, detail = EMAIL_FAILED)

    return {"email": account.email}


@router.post("/verify-email", response_model = Token)
def verify_email(data: VerifyEmail, db = Depends(get_db)):
    account = _find_by_email(db, data.email)

    if account is None:
        raise HTTPException(status_code = 400, detail = "No account is waiting for this email. Sign up again.")
    if account.email_verified:
        raise HTTPException(status_code = 400, detail = "This email is already verified. Sign in instead.")

    try:
        consume_code(db, account, VERIFY, data.code)
    except CodeError as error:
        raise _http_error(error)

    account.email_verified = True
    db.commit()

    return _token_response(account)


@router.post("/resend-code", response_model = CodeSent)
def resend_code(data: EmailOnly, request: Request, db = Depends(get_db)):
    account = _find_by_email(db, data.email)

    if account is None or account.email_verified:
        return {"email": data.email}

    _count_email(request)
    try:
        _send_code(db, account, VERIFY)
    except CodeError as error:
        raise _http_error(error)
    except mailer.EmailNotSent:
        raise HTTPException(status_code = 503, detail = EMAIL_FAILED)

    return {"email": account.email}


@router.post("/password/forgot", response_model = CodeSent)
def forgot_password(data: EmailOnly, request: Request, db = Depends(get_db)):
    """Always answers the same way, so it cannot be used to find out who has an account."""
    _count_email(request)

    account = _find_by_email(db, data.email)

    if account is not None:
        try:
            _send_code(db, account, RESET)
        except CodeError:
            pass
        except mailer.EmailNotSent:
            logger.error("Password reset email to user %s was not sent", account.id)

    return {"email": data.email}


@router.post("/password/reset", response_model = Token)
def reset_password(data: ResetPassword, db = Depends(get_db)):
    account = _find_by_email(db, data.email)

    if account is None:
        raise HTTPException(status_code = 400, detail = "This code has expired. Ask for a new one.")

    try:
        consume_code(db, account, RESET, data.code)
    except CodeError as error:
        raise _http_error(error)

    account.password_hash = hash_password(data.password)
    # The code came to their inbox, so the email is theirs.
    account.email_verified = True
    # Signs out every other device, including whoever knew the old password.
    account.token_version += 1
    db.commit()

    return _token_response(account)


@router.post("/login", response_model = Token)
def login(user: UserLogin, request: Request, db = Depends(get_db)):
    hit(f"login-ip:{client_ip(request)}", LOGIN_LIMIT_PER_IP_PER_MINUTE, 60, TOO_MANY)

    existing_user = _find_for_login(db, user.username)

    # The first limit counts what was typed. The second counts the account, so its username
    # and its email share one allowance. An unknown name is counted twice as well: both
    # cases then reach the limit after the same number of tries and with the same work.
    typed = user.username.strip().lower()
    account_key = f"login-account:{existing_user.id}" if existing_user else f"login-unknown:{typed}"
    hit(f"login-typed:{typed}", LOGIN_LIMIT_PER_USERNAME_PER_MINUTE, 60, TOO_MANY)
    hit(account_key, LOGIN_LIMIT_PER_USERNAME_PER_MINUTE, 60, TOO_MANY)

    password_hash = existing_user.password_hash if existing_user else None
    if not verify_password_or_dummy(user.password, password_hash):
        raise HTTPException(
            status_code = 401,
            detail = "Wrong username, email or password"
        )

    if not existing_user.email_verified:
        # The password was right, so it is fine to tell them where the code goes.
        try:
            _send_code(db, existing_user, VERIFY)
        except CodeError:
            pass
        except mailer.EmailNotSent:
            logger.error("Verification email to user %s was not sent", existing_user.id)

        raise HTTPException(
            status_code = 403,
            detail = {
                "code": "email_not_verified",
                "message": "Verify your email to sign in. We sent you a code.",
                "email": existing_user.email,
            }
        )

    return _token_response(existing_user)


def _unusable_password() -> str:
    """A hash nobody knows the password to. A password reset can replace it later."""
    return hash_password(secrets.token_urlsafe(32))


def _free_username(db, email: str) -> str:
    """The part of the email before the @, with digits added when it is taken."""
    base = "".join(char for char in email.split("@")[0] if char.isalnum() or char in "._-")
    base = base[:USERNAME_MAX - 5]
    if len(base) < USERNAME_MIN:
        base = f"student{base}"

    name = base
    while db.query(User.id).filter(func.lower(User.username) == name.lower()).first() is not None:
        name = f"{base}{secrets.randbelow(9000) + 1000}"
    return name


def _google_account(db, identity: GoogleIdentity, request: Request) -> User:
    """The account of this Google user: already linked, linked now by email, or new."""
    linked = db.query(User).filter(User.google_sub == identity.sub).first()
    if linked is not None:
        return linked

    account = _find_by_email(db, identity.email)

    if account is None:
        hit(f"register:{client_ip(request)}", REGISTER_LIMIT_PER_HOUR, 3600, TOO_MANY_ACCOUNTS)
        account = User(
            email = identity.email,
            username = _free_username(db, identity.email),
            password_hash = _unusable_password(),
        )
        db.add(account)
    elif not account.email_verified:
        # Whoever signed up here never proved the email is theirs. Their password must
        # not open the account now that its real owner has arrived.
        account.password_hash = _unusable_password()
    elif not identity.owns_mailbox or account.google_sub is not None:
        # Either Google cannot vouch that they still own this address, or the account
        # already belongs to another Google user. The password still works.
        raise HTTPException(
            status_code = 400,
            detail = "An account with this email already exists. Sign in with your password."
        )

    account.google_sub = identity.sub
    account.email_verified = True
    return account


@router.post("/google", response_model = Token)
def google_login(data: GoogleLogin, request: Request, db = Depends(get_db)):
    """Signs in with Google. The first time, it links or creates the account."""
    hit(f"login-ip:{client_ip(request)}", LOGIN_LIMIT_PER_IP_PER_MINUTE, 60, TOO_MANY)

    try:
        identity = fetch_identity(data.code, data.code_verifier, data.redirect_uri)
    except GoogleLoginError as error:
        raise HTTPException(status_code = error.status_code, detail = error.message)

    account = _google_account(db, identity, request)
    try:
        db.commit()
    except IntegrityError:
        # Two first sign ins at the same moment; the next try finds the account.
        db.rollback()
        raise HTTPException(status_code = 400, detail = "Google sign in did not work. Please try again.")

    return _token_response(account)


@router.get("/me", response_model = UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model = UserOut)
def change_username(data: UsernameChange, current_user: User = Depends(get_current_user), db = Depends(get_db)):
    """Accounts made with Google get a username from the email, so people can pick their own."""
    hit(f"rename:{current_user.id}", RENAMES_PER_MINUTE, 60, TOO_MANY)

    username = data.username.strip()
    check_username(username)

    # Case insensitive like sign up, but "aki" may become "Aki".
    owner = db.query(User).filter(func.lower(User.username) == username.lower(), User.id != current_user.id).first()
    if owner is not None:
        raise HTTPException(status_code = 400, detail = "That username is taken.")

    current_user.username = username
    try:
        db.commit()
    except IntegrityError:
        # Someone else took it a moment ago.
        db.rollback()
        raise HTTPException(status_code = 400, detail = "That username is taken.")

    return current_user


@router.post("/refresh", response_model = Token)
def refresh_token(current_user: User = Depends(get_current_user), payload: dict = Depends(get_token_payload)):
    """Trades a still valid token for a fresh one, up to MAX_SESSION_DAYS after the last sign in.

    Tokens from before auth_time existed have none, so they start a new window here.
    """
    return _token_response(current_user, auth_time = payload.get("auth_time"))
