"""Tests for the adviser invite code: only people who know it can register as a career adviser."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import app as app_module
from app import ConfigError, create_app
from security import adviser_code_is_valid
from tests.helpers import ADVISER_INVITE_CODE, PASSWORD, AppTestCase
from tools.migrate import apply_migrations

GOOD_KEY = "0123456789abcdef" * 4  # 64 characters
GOOD_CODE = "0123456789abcdef"  # exactly 16 characters, the shortest allowed


class AdviserSignUpTests(AppTestCase):
    """The register page, with a code set in the app (see tests/helpers.py)."""

    def register(self, **fields):
        client = self.app.test_client()
        data = {
            "role": "adviser",
            "full_name": "New Adviser",
            "email": "new.adviser@example.test",
            "password": PASSWORD,
        }
        data.update(fields)
        return self.post(client, "/register", data)

    def adviser_rows(self):
        return self.rows("SELECT id FROM user WHERE email = 'new.adviser@example.test'")

    def assertRefused(self, response):
        """The form is shown again with a message and no account was made."""
        self.assertEqual(response.status_code, 200)
        self.assertIn("valid adviser invite code", self.text(response))
        self.assertEqual(self.adviser_rows(), [])

    def test_the_right_code_creates_an_adviser(self):
        response = self.register(invite_code=ADVISER_INVITE_CODE)
        self.assertEqual(response.status_code, 302)
        row = self.one("SELECT role FROM user WHERE email = 'new.adviser@example.test'")
        self.assertEqual(row["role"], "adviser")

    def test_spaces_around_the_right_code_are_ignored(self):
        response = self.register(invite_code=f"  {ADVISER_INVITE_CODE}  ")
        self.assertEqual(response.status_code, 302)

    def test_a_missing_code_is_refused(self):
        self.assertRefused(self.register(invite_code=""))

    def test_a_form_without_any_code_field_is_refused(self):
        # A hand-made request that leaves the field out, not just an empty one.
        self.assertRefused(self.register())

    def test_a_wrong_code_is_refused(self):
        self.assertRefused(self.register(invite_code="not-the-right-code"))

    def test_codes_that_are_nearly_right_are_refused(self):
        nearly = {
            "one letter changed": ADVISER_INVITE_CODE[:-1] + "x",
            "one letter missing": ADVISER_INVITE_CODE[:-1],
            "one letter added": ADVISER_INVITE_CODE + "x",
            "different capitals": ADVISER_INVITE_CODE.upper(),
            "space inside": ADVISER_INVITE_CODE[:5] + " " + ADVISER_INVITE_CODE[5:],
        }
        for label, code in nearly.items():
            with self.subTest(label):
                self.assertRefused(self.register(invite_code=code))

    def test_a_code_with_accents_or_emoji_is_refused_not_a_crash(self):
        for code in ("códé-secrét", "🔑" * 10):
            with self.subTest(code=code):
                self.assertRefused(self.register(invite_code=code))

    def test_a_wrong_code_does_not_reveal_whether_an_email_is_taken(self):
        self.add_user("adviser", "taken@example.test")
        response = self.register(email="taken@example.test", invite_code="wrong")
        self.assertEqual(response.status_code, 200)
        self.assertIn("valid adviser invite code", self.text(response))
        self.assertNotIn("already in use", self.text(response))

    def test_a_jobseeker_does_not_need_a_code(self):
        adviser = self.add_user("adviser", "someone@example.test")
        response = self.register(
            role="jobseeker",
            full_name="New Jobseeker",
            email="new.jobseeker@example.test",
            assigned_adviser_id=str(adviser),
        )
        self.assertEqual(response.status_code, 302)
        row = self.one(
            "SELECT role FROM user WHERE email = 'new.jobseeker@example.test'"
        )
        self.assertEqual(row["role"], "jobseeker")

    def test_a_wrong_code_does_not_stop_a_jobseeker(self):
        adviser = self.add_user("adviser", "someone@example.test")
        response = self.register(
            role="jobseeker",
            full_name="New Jobseeker",
            email="new.jobseeker@example.test",
            assigned_adviser_id=str(adviser),
            invite_code="wrong",
        )
        self.assertEqual(response.status_code, 302)

    def test_a_jobseeker_cannot_become_an_adviser_later(self):
        # The code only guards sign-up. The role itself still can never change (database rule).
        jobseeker = self.add_user("jobseeker", "stuck@example.test")
        self.assertRejected(
            "UPDATE user SET role = 'adviser' WHERE id = ?", (jobseeker,)
        )

    def test_the_sign_up_page_asks_for_the_code_but_never_shows_it(self):
        page = self.text(self.app.test_client().get("/register"))
        self.assertIn('name="invite_code"', page)
        self.assertNotIn(ADVISER_INVITE_CODE, page)

    def test_a_refused_attempt_does_not_show_the_code_that_was_typed(self):
        response = self.register(invite_code="typed-by-mistake-9999")
        self.assertNotIn("typed-by-mistake-9999", self.text(response))


class SignUpClosedTests(AppTestCase):
    """No code set at all: adviser sign-up is closed, jobseekers are not affected."""

    def setUp(self):
        super().setUp()
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret-not-for-deployment",
                "ADVISER_INVITE_CODE": "",
                "DATABASE": self.db_path,
                "SESSION_COOKIE_SECURE": False,
            }
        )

    def test_nobody_can_register_as_an_adviser(self):
        for code in ("", "anything", ADVISER_INVITE_CODE):
            with self.subTest(code=code):
                client = self.app.test_client()
                response = self.post(
                    client,
                    "/register",
                    {
                        "role": "adviser",
                        "full_name": "New Adviser",
                        "email": "new.adviser@example.test",
                        "password": PASSWORD,
                        "invite_code": code,
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    self.rows(
                        "SELECT id FROM user WHERE email = 'new.adviser@example.test'"
                    ),
                    [],
                )

    def test_a_jobseeker_can_still_register(self):
        client = self.app.test_client()
        response = self.post(
            client,
            "/register",
            {
                "role": "jobseeker",
                "full_name": "New Jobseeker",
                "email": "new.jobseeker@example.test",
                "password": PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 302)


class CodeComparisonTests(unittest.TestCase):
    def test_matches_only_the_exact_code(self):
        self.assertTrue(adviser_code_is_valid(GOOD_CODE, GOOD_CODE))
        self.assertFalse(adviser_code_is_valid(GOOD_CODE + "x", GOOD_CODE))
        self.assertFalse(adviser_code_is_valid(GOOD_CODE.upper(), GOOD_CODE))

    def test_nothing_passes_when_no_code_is_set(self):
        for expected in ("", None):
            for submitted in ("", "anything", None):
                with self.subTest(expected=expected, submitted=submitted):
                    self.assertFalse(adviser_code_is_valid(submitted, expected))

    def test_an_empty_answer_never_passes(self):
        self.assertFalse(adviser_code_is_valid("", GOOD_CODE))
        self.assertFalse(adviser_code_is_valid(None, GOOD_CODE))

    def test_unusual_characters_do_not_crash_it(self):
        self.assertFalse(adviser_code_is_valid("códé🔑", GOOD_CODE))
        self.assertTrue(adviser_code_is_valid("códé-🔑-secret-ok", "códé-🔑-secret-ok"))


class CodeSettingTests(unittest.TestCase):
    """How the app reads ADVISER_INVITE_CODE when it starts."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.env_file = root / ".env"  # only exists if a test writes it
        self.config = {"DATABASE": str(root / "t.sqlite")}
        apply_migrations(self.config["DATABASE"])

        # Start every test with a good secret key and no invite code, and put the real
        # environment back afterwards (python-dotenv writes into os.environ).
        env_patch = mock.patch.dict(os.environ, {}, clear=False)
        env_patch.start()
        self.addCleanup(env_patch.stop)
        os.environ["FLASK_SECRET_KEY"] = GOOD_KEY
        os.environ.pop("ADVISER_INVITE_CODE", None)
        # Never read a real .env from the project folder while testing.
        file_patch = mock.patch.object(app_module, "ENV_FILE", self.env_file)
        file_patch.start()
        self.addCleanup(file_patch.stop)

    def code(self):
        return create_app(self.config).config["ADVISER_INVITE_CODE"]

    def test_no_code_set_means_adviser_sign_up_is_closed(self):
        self.assertEqual(self.code(), "")

    def test_a_blank_code_counts_as_not_set(self):
        os.environ["ADVISER_INVITE_CODE"] = "     "
        self.assertEqual(self.code(), "")

    def test_a_good_code_from_the_environment_is_used(self):
        os.environ["ADVISER_INVITE_CODE"] = GOOD_CODE
        self.assertEqual(self.code(), GOOD_CODE)

    def test_spaces_around_the_code_in_the_environment_are_ignored(self):
        os.environ["ADVISER_INVITE_CODE"] = f"  {GOOD_CODE}  "
        self.assertEqual(self.code(), GOOD_CODE)

    def test_a_code_that_is_too_short_stops_the_app_from_starting(self):
        os.environ["ADVISER_INVITE_CODE"] = GOOD_CODE[:-1]  # 15 characters
        with self.assertRaises(ConfigError) as caught:
            create_app(self.config)
        self.assertIn("ADVISER_INVITE_CODE", str(caught.exception))

    def test_the_code_can_come_from_the_dotenv_file(self):
        self.env_file.write_text(f"ADVISER_INVITE_CODE={GOOD_CODE}\n", encoding="utf-8")
        self.assertEqual(self.code(), GOOD_CODE)

    def test_the_environment_wins_over_the_dotenv_file(self):
        self.env_file.write_text(f"ADVISER_INVITE_CODE={GOOD_CODE}\n", encoding="utf-8")
        os.environ["ADVISER_INVITE_CODE"] = GOOD_CODE[::-1]
        self.assertEqual(self.code(), GOOD_CODE[::-1])

    def test_a_code_passed_in_by_a_test_ignores_the_environment(self):
        # A code this short would stop the app if the environment were read.
        os.environ["ADVISER_INVITE_CODE"] = "short"
        app = create_app({**self.config, "ADVISER_INVITE_CODE": GOOD_CODE})
        self.assertEqual(app.config["ADVISER_INVITE_CODE"], GOOD_CODE)

    def test_the_example_env_file_keeps_adviser_sign_up_closed_until_edited(self):
        example = Path(app_module.__file__).with_name(".env.example")
        lines = example.read_text(encoding="utf-8").splitlines()
        self.assertIn("ADVISER_INVITE_CODE=", [line.strip() for line in lines])

    def test_the_automation_script_does_not_need_a_valid_code(self):
        from tools import run_automations

        os.environ["ADVISER_INVITE_CODE"] = "short"
        os.environ["DATABASE_PATH"] = self.config["DATABASE"]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = run_automations.main(["run_automations.py"])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
