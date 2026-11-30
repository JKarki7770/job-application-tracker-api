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
