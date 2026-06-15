# Worship App

A small Flask app for managing a church song library and weekly worship sets.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SECRET_KEY = "replace-with-a-long-random-value"
flask --app run.py create-admin
flask --app run.py run
```

Open `http://127.0.0.1:5000/` for the public active-sets page, `/songs` for the
individual song chooser, or `/login` for management.

## Legacy database import

Place the existing database in the project root as `songs.db`, then run:

```powershell
flask --app run.py import-legacy songs.db
```

The importer reads the legacy database without modifying it and imports its songs, sets,
set ordering, archive state, and set creation timestamps into `instance/worship.db`.
Run it against an empty song library; existing management users are left untouched.

## Tests

```powershell
pytest
```
