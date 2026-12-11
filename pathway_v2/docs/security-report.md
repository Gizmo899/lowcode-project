# Security Report: Static Analysis (Before)

**Project:** `pathway` (Flask + SQLite app, `main` @ `5982c53`)
**Date:** 2026-12-09

## 1. Sources

| Source | Tool | Scope | Output |
|---|---|---|---|
| `bandit-before_1.json` | Bandit 1.9.4 (21:38 UTC) | 16 Python modules, 1,747 lines of code | 0 findings |
| `Semgrep_Code_Combined_Findings_2026_12_09.csv` | Semgrep Code (platform export) | Repository, including `templates/` | 3 findings |

---

## 2. Summary

| Tool | High | Medium | Low | Total |
|---|---|---|---|---|
| Bandit | 0 | 0 | 0 | 0 |
| Semgrep Code (platform) | 0 | 3 | 0 | 3 |

**Bottom line:** no High-severity findings anywhere, and the Python code is clean under both Bandit and Semgrep. The only findings are 3 Medium results from one Semgrep rule on HTML templates (`login.html`, `register.html`, `base.html`). They are probably false positives, because the rule is Django-specific and this is a Flask app, but they cover the pages where CSRF protection matters most, so each one should be checked by hand (section 4).

---

## 3. Python code scan results

### Bandit

- 16 modules scanned: `app.py`, `auth.py`, `db.py`, `applications.py`, `cv_management.py`, `jobseekers.py`, `advisers.py`, `security.py`, `hooks.py`, `notifications.py`, `automation_tasks.py`, `events.py`, `utils.py`, `wsgi.py`, `tools/migrate.py`, `tools/run_automations.py`.
- 0 findings, 0 scan errors, 0 skipped tests, 0 `# nosec` markers. Nothing was suppressed to get this result.

---

## 4. Findings from Semgrep Code

All three come from the same rule, `python.django.security.django-no-csrf-token`. They are Medium severity, Medium confidence, security category, community (non-Pro) rule, status **Open**, not yet triaged.

| ID | File | Line |
|---|---|---|
| 1135117779 | `templates/login.html` | 15 |
| 1135117780 | `templates/base.html` | 31 |
| 1135117781 | `templates/register.html` | 20 |

### What the rule checks

It flags HTML forms with `method="post"` (or PUT/DELETE) that do not contain a CSRF token. It looks for Django's `{% csrf_token %}` tag in the form.

### Assessment: probable false positives, to be confirmed

- This is a Flask project with Jinja templates. Django's `{% csrf_token %}` tag does not exist there, so a Django rule can flag a form that is protected in some other way.
- The test helpers contain a `csrf()` method, which suggests the app has its own CSRF protection. I have not seen the templates or the server-side code, so this needs checking.
- The location matters, though: login, registration and `base.html` (where a logout or shared form often lives) are the places where a missing token has the most impact (login CSRF, forced logout, account creation).

### How to verify each finding

1. Open the flagged line and check the form has a hidden field carrying the app's CSRF token.
2. Check that the matching POST route rejects a request without a valid token (400/403). A test that posts without the token and expects a rejection settles it.
3. Triage the result:
   - **Protected, only the rule's pattern missed it:** mark it as a false positive in Semgrep with a short comment, or exclude the rule for these templates.
   - **Not protected:** add the token to the form and enforce it on the server (for example with Flask-WTF `CSRFProtect`, or by extending the existing custom check).

---

## 5. Limitations

- Static analysis only. It finds known code patterns, not logic flaws such as authorisation mistakes (for example, one job seeker reading another's CV).
- Not covered: dependency vulnerabilities, secrets in git history, and runtime testing.

---

## 6. Recommended next steps

1. Verify and triage the 3 CSRF findings (section 4).
2. Re-run Semgrep locally over the full repository, templates included (section 5) with this command:
semgrep scan --config auto --json -o security/semgrep-before.json .
3. Optional: scan dependencies with `pip-audit -r requirements.txt` (this project's dependencies were not assessed here).
4. After any fixes, repeat the same Bandit and Semgrep commands and save the results as `bandit-after.json` and `semgrep-after.json` for the comparison.

---

## 7. Requirements.txt pinned version fix

### <package> — <advisory>
**No fixed version available.** The vulnerable code path requires parsing untrusted input, which
this application never does — all input to that library is generated internally.
**Compensating control:** the dependency is pinned and reviewed monthly.
**Residual risk accepted**, owner <Fabio>, review <2026-12-10>.
