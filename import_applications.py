import argparse
import csv
from pathlib import Path

from pydantic import ValidationError

from database import create_application, initialize_database
from schemas import ApplicationCreate


def main():
    parser = argparse.ArgumentParser(description="Preview or save applications from a CSV.")
    parser.add_argument("csv_path", type=Path, help="Path to the CSV file")
    parser.add_argument("--save", action="store_true", help="Save valid rows to SQLite")
    args = parser.parse_args()

    with args.csv_path.open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        missing = set(ApplicationCreate.model_fields) - set(reader.fieldnames or [])

        if missing:
            parser.error(f"Missing CSV columns: {', '.join(sorted(missing))}")

        if args.save:
            initialize_database()

        for row in reader:
            try:
                application = ApplicationCreate.model_validate(row)
            except ValidationError as exc:
                print(f"Line {reader.line_num}: invalid row")
                for error in exc.errors():
                    field = ".".join(str(part) for part in error["loc"])
                    print(f"  {field}: {error['msg']}")
                continue

            label = f"Line {reader.line_num}: {application.company} / {application.job_id}"

            if not args.save:
                print(f"{label} — ready")
                continue

            saved = create_application(application)
            if saved is None:
                print(f"{label} — skipped duplicate")
            else:
                print(f"{label} — saved as draft (id={saved['id']})")


if __name__ == "__main__":
    main()
