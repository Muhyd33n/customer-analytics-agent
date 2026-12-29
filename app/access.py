"""Access code and daily question limit for a hosted copy of the app.

Both are controlled by environment variables and are off by default, so the
app stays open and unlimited when it runs on the owner's own computer.
"""

import hashlib
import hmac
import os
import threading
from datetime import datetime, timezone

COOKIE_NAME = "access"
MIN_CODE_LENGTH = 10
DEFAULT_DAILY_LIMIT = 50


def get_access_code():
    return os.getenv("ACCESS_CODE", "").strip()


def is_correct_code(code):
    return hmac.compare_digest(
        code.strip().encode(), get_access_code().encode()
    )


def create_token():
    """
    Build the cookie value: proof of knowing the code, not the code itself.

    It depends only on the code, so visitors stay signed in when the host
    restarts the app, and changing the code signs everyone out.
    """
    return hmac.new(
        get_access_code().encode(), b"signed-in", hashlib.sha256
    ).hexdigest()


def has_access(token):
    if not get_access_code():
        return True

    return token is not None and hmac.compare_digest(
        token.encode(), create_token().encode()
    )


def get_daily_limit():
    """Return the question limit, or None when there is no limit."""
    value = os.getenv("DAILY_QUESTION_LIMIT", "").strip()

    if value:
        return int(value)

    return DEFAULT_DAILY_LIMIT if get_access_code() else None


def check_hosting_settings(host):
    """Refuse to start an app that others can reach but is not protected."""
    code = get_access_code()

    if host != "127.0.0.1" and not code:
        raise SystemExit(
            "ACCESS_CODE must be set when the app is open to other computers."
        )

    if code and len(code) < MIN_CODE_LENGTH:
        raise SystemExit(
            f"ACCESS_CODE must have at least {MIN_CODE_LENGTH} characters."
        )

    try:
        limit = get_daily_limit()
    except ValueError:
        limit = -1

    if limit is not None and limit < 0:
        raise SystemExit("DAILY_QUESTION_LIMIT must be a whole number.")


class DailyCounter:
    """
    Counts questions from all visitors, starting again at midnight UTC.

    The count is held in memory, so it also starts again when the app
    restarts. The budget on the OpenAI account is the final safeguard.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._day = None
        self._count = 0

    def take(self, limit):
        """Use one question. Returns False if none are left today."""
        today = datetime.now(timezone.utc).date()

        with self._lock:
            if today != self._day:
                self._day = today
                self._count = 0

            if limit is not None and self._count >= limit:
                return False

            self._count += 1
            return True
