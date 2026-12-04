# Job Application Tracker API
[![Python tests](https://github.com/JKarki7770/job-application-tracker-api/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/JKarki7770/job-application-tracker-api/actions/workflows/tests.yml)

A REST API for tracking job applications, built with Python, FastAPI, and SQLite.
It prevents duplicate entries and records when a draft is marked as submitted.

## API preview

![Swagger UI showing the five Job Application Tracker API endpoints](docs/api-docs.png)
## Run locally

Developed with Python 3.13. From the repository folder, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Keep Uvicorn running, then open the [interactive API docs](http://127.0.0.1:8000/docs) in your browser. This address points to your own computer, so each visitor needs to start their own local copy of the API. The app creates its SQLite database on startup.
The app creates its SQLite database on startup.

## Try the API

1. Use `POST /applications` to create a fictional application for `Example
   Software`. Use `DEMO-001` as the job ID, `Backend Engineer` as the job title,
   and `remote` as the work arrangement. The application starts as a draft.
2. Use `GET /applications?work_arrangement=remote` to list remote applications.
3. Use `PATCH /applications/{application_id}/status` with the ID from step 1
   and the body `{"status": "submitted", "confirmation_date": "2026-12-01"}`.
4. Use `GET /applications?work_arrangement=remote&status=submitted` to list
   remote applications marked as submitted.
5. Use `GET /applications/{application_id}/history` to see the recorded change.


## Import applications from CSV

The CSV must include `company`, `job_id`, `job_title`, and `work_arrangement`.
Use `remote`, `hybrid`, or `on-site` for `work_arrangement`.

Preview the sample first, then add `--save` to write valid rows to SQLite:

```bash
python import_applications.py sample-applications.csv
python import_applications.py sample-applications.csv --save
```

Imported records start as drafts. Rows with an existing company and job ID
are skipped. The included CSV contains fictional data.


## Run the tests

```bash
python -m pytest -q
```

Tests use a temporary SQLite database.
