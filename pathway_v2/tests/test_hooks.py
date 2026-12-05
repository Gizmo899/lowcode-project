"""Tests for the POST /hooks/signup webhook. They use a temporary database, never app.db."""

import re
from datetime import date
from unittest.mock import patch

from tests.helpers import AppTestCase

GOOD = {"name": "Sam Example", "email": "sam@example.ie", "company": "Example Ltd"}
REFERENCE_SHAPE = re.compile(r"CB-\d{8}-\d{4}")


class SignupHookTests(AppTestCase):
    def call(self, payload=GOOD, **kwargs):
        # A brand-new client: no session and no CSRF token, like a real webhook caller.
        return self.app.test_client().post("/hooks/signup", json=payload, **kwargs)

    # ----- the good path
    def test_valid_signup_returns_a_reference(self):
        response = self.call()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.get_json()), ["reference"])
        self.assertRegex(response.get_json()["reference"], REFERENCE_SHAPE)

    def test_reference_is_date_then_four_digits(self):
        with (
            patch("hooks.irish_today", return_value=date(2026, 1, 5)),
            patch("hooks.secrets.randbelow", return_value=7),
        ):
            response = self.call()
        self.assertEqual(response.get_json(), {"reference": "CB-20260105-0007"})

    def test_extra_fields_and_surrounding_spaces_are_fine(self):
        response = self.call({**GOOD, "email": "  sam@example.ie  ", "plan": "free"})
        self.assertEqual(response.status_code, 200)

    # ----- required fields
    def test_each_missing_field_is_refused(self):
        for field in GOOD:
            with self.subTest(field=field):
                payload = {key: value for key, value in GOOD.items() if key != field}
                response = self.call(payload)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.get_json()["error"])

    def test_empty_blank_and_non_text_values_are_refused(self):
        for bad in ("", "   ", None, 123, ["x"], {"a": 1}, True):
            for field in GOOD:
                with self.subTest(field=field, value=bad):
                    response = self.call({**GOOD, field: bad})
                    self.assertEqual(response.status_code, 400)
                    self.assertIn("error", response.get_json())

    # ----- email shape
    def test_badly_formed_emails_are_refused(self):
        for bad in (
            "not-an-email",
            "sam@",
            "@example.ie",
            "sam@example",
            "sam@@example.ie",
            "sam example@example.ie",
            "sam@exa mple.ie",
            "sam@example.ie, x@example.ie",
            "sam@example.ie?bcc=x@example.ie",
            "sam@example..ie",
            ".sam@example.ie",
        ):
            with self.subTest(email=bad):
                response = self.call({**GOOD, "email": bad})
                self.assertEqual(response.status_code, 400)
                self.assertIn("email", response.get_json()["error"])

    # ----- the body itself
    def test_bodies_that_are_not_a_json_object_are_refused(self):
        for body in ("", "not json", "[]", '"text"', "42", "null"):
            with self.subTest(body=body):
                response = self.app.test_client().post(
                    "/hooks/signup", data=body, content_type="application/json"
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())

    def test_a_form_post_is_refused_with_json_not_a_page(self):
        response = self.app.test_client().post("/hooks/signup", data=GOOD)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.mimetype, "application/json")

    def test_too_large_a_body_gives_json_not_a_redirect(self):
        self.app.config["MAX_CONTENT_LENGTH"] = 200
        response = self.call({**GOOD, "company": "x" * 1000})
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.mimetype, "application/json")

    def test_only_post_is_allowed(self):
        self.assertEqual(self.app.test_client().get("/hooks/signup").status_code, 405)

    # ----- what must not happen
    def test_errors_never_repeat_what_was_sent(self):
        response = self.call(
            {"name": "Secret Person", "email": "secret@bad", "company": "Hidden Co"}
        )
        self.assertEqual(response.status_code, 400)
        body = response.get_data(as_text=True)
        for private in ("Secret Person", "secret@bad", "Hidden Co"):
            self.assertNotIn(private, body)

    def test_nothing_is_saved(self):
        before = self.one("SELECT COUNT(*) FROM user")[0]
        self.call()
        self.call({**GOOD, "email": "nope"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM user")[0], before)

    def test_the_csrf_exemption_covers_only_the_webhook(self):
        # An ordinary browser-form POST without a token must still be refused.
        response = self.app.test_client().post(
            "/login", data={"email": "a@example.ie", "password": "x"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("security token", response.get_data(as_text=True))
