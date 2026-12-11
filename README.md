# Traffic-Prediction — reconstructed Django application

A local-first traffic and weather information portfolio application, reconstructed from the security remediation branch of the original Django app. The project includes account registration, role-separated login, feedback, an administrator dashboard, optional provider integration and Folium route visualization.

**Status:** Source restored; local tests and deployment checks required. The original accident-risk model and training dataset are unavailable. Accident-risk output stays disabled because the original prediction function ignored live input. This project is not a validated road-safety predictor.

## Windows quick start

Clone the security branch, not the old main branch. Python 3.12 or 3.13 recommended; Django 5.2.12+ also supports Python 3.14.

```powershell
git clone --branch security/harden-auth-and-secrets --single-branch https://github.com/FasalRahman46/Traffic-Prediction.git Traffic-Prediction-Restored
cd Traffic-Prediction-Restored
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_local.py
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test trafficapp -v 2
```

The tests include mocked traffic/weather responses and require no live provider keys. A fresh local SQLite database is created by migrate. Never copy a production database into this project without authorization and a secure backup.

Start the development server:

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ in your browser. Register a fictional test user at /register/, then sign in at /login/. To provision an application administrator, use a separate terminal in the project folder:

```powershell
.\.venv\Scripts\python.exe manage.py set_traffic_password admin demo_admin --create-admin --email admin@example.invalid
```

Enter a unique test password of 12–128 characters when prompted. Sign in at /adlogin/. Public administrator registration is forbidden. Regular users cannot open /adminhome/ or /feedbacklist/.

## Optional live providers

The local setup script generates a random Django secret and private .env file. It never overwrites an existing file. No provider keys are needed for registration, login, feedback or tests. Without keys, traffic and weather requests return a controlled HTTP 503. If you want live results, set new restricted GOOGLE_MAPS_API_KEY and OPENWEATHER_API_KEY values in .env. Do not commit .env or paste keys into chat. Live requests may incur provider charges.

## Structure

- manage.py — Django CLI
- traffic/ — settings, URL routing, WSGI and ASGI
- trafficapp/ — restored app, models, forms, views, role/session security, templates, static assets and migrations
- trafficapp/tests.py — security and application smoke tests
- setup_local.py — local secret generation
- requirements.txt — Python dependencies
- SECURITY.md — credential and deployment remediation

The original unused scaler artifact is preserved but not loaded. Compiled Python caches were removed from the reconstructed tree.

## Security and limitations

Review SECURITY.md before merging. The original main branch and historical commits may still contain revoked credentials. This reconstruction does not rewrite history. Existing legacy accounts, if ever imported, must have their passwords reset after migration 0006. A fresh database contains no historical records. The local development server is not intended for public exposure. Configure production HTTPS, rate limiting, account uniqueness, secure database backups and review native Django authentication before public deployment. Runtime tests must be executed and reviewed before merging.
