"""Webhook routes: addresses that other systems (for example a Make scenario) call with JSON.

These routes are not browser forms, so they have no CSRF token (see security.validate_csrf).
They do not read the session or the database, and they store and log nothing: the name, email
and company are checked and then dropped.
"""

import secrets

from flask import Blueprint, request

from utils import irish_today, valid_email

bp = Blueprint("hooks", __name__, url_prefix="/hooks")

REQUIRED_FIELDS = ("name", "email", "company")


def make_reference():
    """Return CB-YYYYMMDD-NNNN: today's date in Irish time, then four random digits."""
    return f"CB-{irish_today():%Y%m%d}-{secrets.randbelow(10_000):04d}"


def bad_request(message):
    # Messages name the field only. They never repeat what was sent, so no personal data
    # comes back in a response.
    return {"error": message}, 400


@bp.post("/signup")
def signup():
    data = request.get_json(
        silent=True
    )  # None if the body is missing or is not valid JSON
    if not isinstance(data, dict):
        return bad_request("Send a JSON object with name, email and company.")

    values = {}
    problems = []
    for field in REQUIRED_FIELDS:
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            values[field] = value.strip()
        else:
            problems.append(field)
    if problems:
        return bad_request(
            "Missing or empty (text required): " + ", ".join(problems) + "."
        )

    if not valid_email(values["email"]):
        return bad_request("email is not a valid email address.")

    return {"reference": make_reference()}, 200


@bp.errorhandler(413)
def too_large(_error):
    # Without this, the app-wide 413 handler would redirect to the CV page, which makes no
    # sense for a program calling a webhook.
    return {"error": "The request body is too large."}, 413
