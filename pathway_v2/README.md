# Pathway — Job Application Tracker

Pathway is a Flask web application that helps jobseekers organise their job applications and CVs, while allowing each jobseeker to work with a career adviser. Advisers can review the CVs of the jobseekers assigned to them and view those jobseekers' application records.

The application uses SQLite for data storage and server-rendered HTML templates for its interface.

## Features

### For jobseekers

- Create an account and sign in securely.
- Choose an available career adviser when registering. An adviser assignment cannot be changed later.
- Maintain a personal profile.
- Upload, rename, replace, download and delete CVs. Supported formats are PDF, DOC and DOCX, with a maximum file size of 1 MB. Uploaded files are stored in the SQLite database and begin in a waiting-for-review state.
- Create, edit and delete job application records, including the company, job title, application date, current stage, advert URL and personal notes.
- Track application stages: `applied`, `interview`, `rejected` and `withdrawn`.
- View notifications, CV decisions and a weekly application digest.
- Close their account.

### For career advisers

- An adviser can register only with an invite code, then can work only with the jobseekers who chose him/her.
- View the jobseekers assigned to them.
- View assigned jobseekers' application records (read-only).
- Review an assigned jobseeker's CV by approving or rejecting it, with an optional comment when rejecting.
- Edit their own name and email.
- Close their own account with their password.

### In-app automations

A separate script, `tools/run_automations.py`, is designed to run hourly:

- A follow-up reminder becomes due seven days after the application date entered by the jobseeker. While the application remains at the `applied` stage, the script creates an in-app nudge and schedules another reminder seven days later.
- If an application moves out of the `applied` stage, its pending follow-up reminder is skipped.
- On Mondays from 08:00 Irish time, the script creates a notification that a jobseeker's weekly digest is ready. The digest figures are calculated when the digest page is opened.
- Read notifications and completed reminders older than 90 days are removed during the tidy-up task.

These automations create in-app notifications; the current implementation does not send outbound emails.

## Technology

- Python 3.11 or newer
- Flask 3.x
- SQLite
- Jinja templates, HTML, CSS and JavaScript
- `python-dotenv` for local environment configuration
- `pytest` and Python's `unittest` framework for tests


### 1. Run the web application

```bash
python -m venv .venv
.venv\Scripts\activate            (Windows)     source .venv/bin/activate     (Mac and Linux)
pip install -r requirements.txt
```

1. Copy `.env.example` to `.env` and put a real secret after `FLASK_SECRET_KEY=` (the file tells you how to make one). Never commit `.env`. If career advisers should be able to create their own accounts, also put an invite code after `ADVISER_INVITE_CODE=` (the file tells you how to make one) and give it only to advisers you have checked. Leave it empty and nobody can register as an adviser.
2. Build the database from the files in `schema/`:

```bash
python tools/migrate.py app.db

The database file is `app.db` in the project folder. To use another file, set `DATABASE_PATH`. The app never creates or changes tables by itself: to change the database, add a new numbered file such as `schema/002_description.sql` and run the migration tool again. Never edit a migration that has already been applied.
```

```bash
flask --app wsgi run --debug
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. The `--debug` option is intended for local development only.


## Running the tests

Run the test suite from the project directory:

```bash
python -m unittest discover -s tests -t .
```

The project also includes `pytest`, so this command can be used as an alternative:

```bash
python -m pytest
```

The tests use temporary test databases rather than the development `app.db` file.

## Running the scheduled automations

First, run the automation script manually to check that it can access the database:

```bash
python tools/run_automations.py app.db
```

The script prints counts for the tasks it processed; it does not print personal data. It is designed to be safe to run repeatedly. Running it manually processes any reminders and digest notifications that are due, so use the intended application database.

To enable the automations continuously, schedule this command to run **once every hour** on the host machine:

```bash
python tools/run_automations.py app.db
```

## Database migrations

Database structure is maintained in `schema/` using numbered SQL files, for example `001_initial.sql`.

- Do not edit a migration that has already been applied to a database.
- To change the schema, add a new numbered migration file (for example, `002_add_a_field.sql`).
- Run `python tools/migrate.py app.db` to apply migrations that have not yet been recorded.

## Project structure

```text
.
├── app.py                  # Flask application factory and configuration
├── wsgi.py                 # WSGI entry point (wsgi:app)
├── auth.py                 # Registration, sign-in and sign-out
├── jobseekers.py           # Jobseeker dashboard and profile routes
├── advisers.py             # Adviser dashboard and CV review routes
├── applications.py         # Job application management
├── cv_management.py        # CV upload and management
├── notifications.py        # In-app notifications
├── hooks.py                # JSON signup hook
├── db.py                   # SQLite data-access functions
├── security.py             # CSRF and role/access-control helpers
├── utils.py                # Validation and date/time helpers
├── automation_tasks.py     # Reminder, digest and tidy-up tasks
├── schema/                 # Numbered SQL database migrations
├── tools/
│   ├── migrate.py          # Apply database migrations
│   └── run_automations.py  # Run scheduled tasks
├── templates/              # Jinja HTML templates
├── static/                 # CSS and JavaScript assets
├── tests/                  # Automated tests
└── docs/                   # Data model, data flow and security documentation
```

## Security and privacy notes

Pathway includes password hashing, server-side role checks, CSRF protection for state-changing browser requests, secure session-cookie options and validation of uploaded CV file types and sizes. These controls do not replace secure hosting and operational safeguards.

The SQLite database contains personal information and uploaded CV file contents. Anyone who can access the database file may be able to access that information. Restrict access to the host and database, protect backups, and use encrypted storage appropriate to the deployment.

Before deploying beyond a local development environment:

- Serve the application over HTTPS and set `COOKIE_SECURE=1`.
- Use a production WSGI server with the `wsgi:app` entry point; do not use Flask's development server in production.
- Keep `FLASK_SECRET_KEY` private and provide it through the deployment environment or a protected `.env` file.
- Keep the database and backups out of public web directories and limit who can access them.
- Configure suitable request limits, rate limiting and operational monitoring at the hosting layer.

**Never commit `.env`, database files, virtual environments, logs or other local runtime data to GitHub.** The repository's `.gitignore` excludes common local files, but check the Git staging area before every push. If a real secret has already been pushed to a remote repository, replace/rotate it; removing the file in a later commit does not make the exposed value safe again.

## Documentation

Further project documentation is available in `docs/`:

- [`data-model.md`](docs/data-model.md) — entities, relationships, permissions and database rules.
- [`data-flow.md`](docs/data-flow.md) — application data flows and trust boundaries.
- [`data-protection.md`](docs/data-protection.md) — personal data, access, retention and protection considerations.
- [`threat-analysis.md`](docs/threat-analysis.md) — security threat analysis and mitigations.

