"""Flask application factory for the Job Application Tracker.

Build the database first: python tools/migrate.py app.db
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, session, url_for

from db import init_app
from security import csrf_token, validate_csrf
from utils import MAX_CV_BYTES, mailto_link

# The optional .env file sits next to this file, whatever folder the app is started from.
ENV_FILE = Path(__file__).resolve().parent / ".env"

MIN_SECRET_KEY_LENGTH = 32
# These values have appeared in this project's code or docs, so anyone can look them up.
# They must never be used to sign session cookies.
KNOWN_PUBLIC_SECRET_KEYS = {
    "dev-only-change-this-secret-before-deployment",
    "replace-with-a-long-random-secret",
}
HOW_TO_MAKE_A_KEY = 'python -c "import secrets; print(secrets.token_hex(32))"'
# The adviser invite code must be long enough that nobody can guess it.
MIN_ADVISER_INVITE_CODE_LENGTH = 16
HOW_TO_MAKE_A_CODE = 'python -c "import secrets; print(secrets.token_hex(16))"'


class ConfigError(RuntimeError):
    """The app is configured in a way that would be unsafe to run."""


def _secret_key_from_environment():
    """Return FLASK_SECRET_KEY, or refuse to continue if it is missing or unsafe."""
    secret = os.environ.get("FLASK_SECRET_KEY", "").strip()
    if not secret:
        raise ConfigError(
            "FLASK_SECRET_KEY is not set. Put it in the environment or in a .env file "
            f"next to app.py. To make one, run: {HOW_TO_MAKE_A_KEY}"
        )
    if secret in KNOWN_PUBLIC_SECRET_KEYS or len(secret) < MIN_SECRET_KEY_LENGTH:
        raise ConfigError(
            "FLASK_SECRET_KEY is a known example value or is shorter than "
            f"{MIN_SECRET_KEY_LENGTH} characters, so it is not safe for signing sessions. "
            f"To make a new one, run: {HOW_TO_MAKE_A_KEY}"
        )
    return secret


def _adviser_invite_code_from_environment():
    """Return ADVISER_INVITE_CODE. An empty result means adviser sign-up is closed."""
    code = os.environ.get("ADVISER_INVITE_CODE", "").strip()
    if not code:
        return ""  # not set: nobody can register as an adviser
    if len(code) < MIN_ADVISER_INVITE_CODE_LENGTH:
        raise ConfigError(
            f"ADVISER_INVITE_CODE is shorter than {MIN_ADVISER_INVITE_CODE_LENGTH} "
            "characters, so it could be guessed. Make a new one with: "
            f"{HOW_TO_MAKE_A_CODE} (or leave it empty to close adviser sign-up)."
        )
    return code


def create_app(test_config=None):
    # Values already set in the real environment win over the .env file.
    load_dotenv(ENV_FILE)
    # Check the secret first, so a badly configured app stops before it touches the disk.
    secret_key = (test_config or {}).get("SECRET_KEY") or _secret_key_from_environment()
    # The adviser invite code works the same way: a test (or a script) can pass its own value,
    # and then neither the environment nor the real .env file is read for it.
    if "ADVISER_INVITE_CODE" in (test_config or {}):
        adviser_invite_code = test_config["ADVISER_INVITE_CODE"]
    else:
        adviser_invite_code = _adviser_invite_code_from_environment()

    project_dir = Path(__file__).resolve().parent

    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=secret_key,
        # Whoever registers as an adviser must type this code. Empty means nobody can.
        ADVISER_INVITE_CODE=adviser_invite_code,
        # The tables are built by tools/migrate.py, never by the app itself.
        DATABASE=os.environ.get("DATABASE_PATH", str(project_dir / "app.db")),
        # A CV can be at most MAX_CV_BYTES (1 MB). The request limit is a little larger so the
        # form's own overhead fits; cv_management checks the exact file size.
        MAX_CONTENT_LENGTH=int(
            os.environ.get("MAX_UPLOAD_BYTES", MAX_CV_BYTES + 100_000)
        ),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0").lower()
        in {"1", "true", "yes"},
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        TRUSTED_HOSTS=None,
    )
    if test_config:
        app.config.update(test_config)

    init_app(app)
    # Templates build email links with {{ address|mailto }}, which only ever returns a plain,
    # valid address (see utils.mailto_link).
    app.add_template_filter(mailto_link, "mailto")

    from advisers import bp as advisers_bp
    from applications import bp as applications_bp
    from auth import bp as auth_bp
    from cv_management import bp as cv_management_bp
    from hooks import bp as hooks_bp
    from jobseekers import bp as jobseekers_bp
    from notifications import bp as notifications_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(jobseekers_bp)
    app.register_blueprint(advisers_bp)
    app.register_blueprint(applications_bp)
    app.register_blueprint(cv_management_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(hooks_bp)

    @app.before_request
    def protect_state_changes():
        validate_csrf()

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'self'",
        )
        return response

    @app.context_processor
    def inject_template_values():
        return {"csrf_token": csrf_token, "now_year": datetime.now().year}

    @app.get("/")
    def index():
        if not session.get("user_id"):
            return render_template("home.html")
        if session.get("role") == "adviser":
            return redirect(url_for("advisers.dashboard"))
        return redirect(url_for("jobseekers.dashboard"))

    @app.get("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.errorhandler(400)
    def bad_request(error):
        return render_template(
            "error.html",
            code=400,
            message=getattr(
                error, "description", "The request could not be processed."
            ),
        ), 400

    @app.errorhandler(401)
    def unauthorised(_error):
        return render_template(
            "error.html", code=401, message="Please sign in to access this page."
        ), 401

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template(
            "error.html",
            code=403,
            message="You do not have permission to access this information.",
        ), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template(
            "error.html", code=404, message="The page or record could not be found."
        ), 404

    @app.errorhandler(413)
    def too_large(_error):
        flash("That CV is over the 1 MB limit. Please upload a smaller file.", "error")
        return redirect(url_for("cv_management.manage")), 303

    return app


if __name__ == "__main__":
    try:
        app = create_app()
    except ConfigError as error:
        sys.exit(f"Cannot start Pathway: {error}")
    app.run(host="127.0.0.1", port=5000, debug=False)
