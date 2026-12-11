"""Small security helpers for CSRF protection and access control."""

import hmac
import secrets
from functools import wraps

from flask import abort, flash, redirect, request, session, url_for


def csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def validate_csrf():
    # Webhooks are called by other programs with JSON, not by a browser form, so they have no
    # CSRF token. They never read the session, so there is no cookie for an attacker to ride on.
    if request.blueprint == "hooks":
        return
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        submitted = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if (
            not submitted
            or not expected
            or not hmac.compare_digest(submitted, expected)
        ):
            abort(
                400,
                description="The form security token was missing or expired. Please go back and try again.",
            )


def adviser_code_is_valid(submitted, expected):
    """True only when an invite code is set and the typed code matches it exactly.

    If no code is set (expected is empty), nobody can pass, not even with an empty field.
    hmac.compare_digest compares in a way that does not leak how much of the code was right.
    Both sides are turned into bytes first, so a code with accents or emoji cannot crash it.
    """
    if not expected or not submitted:
        return False
    return hmac.compare_digest(submitted.encode("utf-8"), expected.encode("utf-8"))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please sign in to continue.", "info")
                return redirect(url_for("auth.login", next=request.path))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
