CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    company TEXT NOT NULL COLLATE NOCASE,
    job_id TEXT NOT NULL,
    job_title TEXT NOT NULL,
    work_arrangement TEXT NOT NULL
        CHECK (work_arrangement IN ('remote', 'hybrid', 'on-site')),
    status TEXT NOT NULL DEFAULT 'draft',
    UNIQUE (company, job_id)
);

CREATE TABLE IF NOT EXISTS application_status_history (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES applications(id),
    previous_status TEXT NOT NULL,
    new_status TEXT NOT NULL,
    confirmation_date TEXT,
    changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (new_status <> 'submitted' OR confirmation_date IS NOT NULL)
);
