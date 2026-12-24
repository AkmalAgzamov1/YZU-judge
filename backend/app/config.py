
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY is not set")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not set")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Comma separated. In production the site and the API share one origin behind Caddy,
# so this only matters for the Vite dev server.
CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]

JWT_ALGORITHM = "HS256"

# Refreshing keeps active users signed in, but never longer than this after the
# password was typed, so a stolen token cannot be renewed forever.
MAX_SESSION_DAYS = int(os.getenv("MAX_SESSION_DAYS", 30))

# 7 days by default. The frontend swaps tokens for fresh ones while the site is in use,
# so active students stay signed in, including through a 3 hour mock exam.
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7))

# Verification and password reset emails go out through Resend (resend.com).
# Without a key, for local development, the email is printed to the API log instead.
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
EMAIL_FROM = os.getenv("EMAIL_FROM", "YZU Judge <codes@send.yzujudge.com>")

# "Continue with Google". Both come from an OAuth client in the Google Cloud console.
# Without them the endpoint answers 503; the frontend hides its button on its own when
# it was built without VITE_GOOGLE_CLIENT_ID.
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()

# The interactive docs and the OpenAPI schema are a map of every endpoint. Development
# keeps them (npm run gen:api reads the schema); docker-compose.prod.yml turns them off.
API_DOCS = os.getenv("API_DOCS", "on").lower() != "off"

# Sign up and code-email rate limits.
#
# Whole classes register from one campus address, so a low per network limit made a
# lab compete with itself: half of 60 students got "Too many new accounts". The per
# network numbers are therefore high. The real ceiling is the provider's daily email
# quota below, because every code is one email and accounts cannot be verified without it.
# All of these can be raised in .env for a bigger class or a paid Resend plan.
REGISTER_LIMIT_PER_HOUR = int(os.getenv("REGISTER_LIMIT_PER_HOUR", 500))
LOGIN_LIMIT_PER_IP_PER_MINUTE = int(os.getenv("LOGIN_LIMIT_PER_IP_PER_MINUTE", 120))
LOGIN_LIMIT_PER_USERNAME_PER_MINUTE = int(os.getenv("LOGIN_LIMIT_PER_USERNAME_PER_MINUTE", 10))
EMAILS_PER_IP_PER_HOUR = int(os.getenv("EMAILS_PER_IP_PER_HOUR", 200))
# Resend's free plan sends 100 emails a day. Keep a small buffer; a paid plan raises this.
EMAILS_PER_DAY_GLOBAL = int(os.getenv("EMAILS_PER_DAY_GLOBAL", 90))
