import sqlite3
from contextlib import closing
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_DIR / "applications.db"
SCHEMA_PATH = PROJECT_DIR / "schema.sql"


def initialize_database():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.executescript(schema)
