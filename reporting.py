from collections import Counter, defaultdict
from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from database import tracker_snapshot
from schemas import STATUS_TRANSITIONS

WAITING_STAGES = {
    "submitted": "awaiting_response",
    "interview": "interview_pending",
    "offered": "offer_pending",
}


def dashboard_data():
    applications, events = tracker_snapshot()
    submitted_dates = {
        event["application_id"]: event["confirmation_date"]
        for event in events
        if event["new_status"] == "submitted"
    }
    flows = Counter(
        (event["previous_status"], event["new_status"])
        for event in events
        if event["previous_status"] != "draft"
    )
    for application in applications:
        waiting = WAITING_STAGES.get(application["status"])
        if waiting:
            flows[application["status"], waiting] += 1
        application["submitted_on"] = submitted_dates.get(application["id"])

    return {
        "applications": applications,
        "counts": {
            "tracked": len(applications),
            "submitted": sum(row["status"] != "draft" for row in applications),
            "interviews": sum(event["new_status"] == "interview" for event in events),
            "offers": sum(event["new_status"] == "offered" for event in events),
        },
        "flows": [
            {"source": source, "target": target, "count": count}
            for (source, target), count in flows.items()
        ],
        "transitions": STATUS_TRANSITIONS,
    }


def build_workbook():
    applications, events = tracker_snapshot()
    history = defaultdict(list)
    for event in events:
        history[event["application_id"]].append(event)

    workbook = Workbook()
    applications_sheet = workbook.active
    applications_sheet.title = "Applications"
    applications_sheet.append([
        "Tracker ID", "Company", "Job title", "Job ID", "Work arrangement",
        "Status", "Submitted on",
    ])
    for row in applications:
        submitted_on = next(
            (event["confirmation_date"] for event in history[row["id"]]
             if event["new_status"] == "submitted"),
            None,
        )
        applications_sheet.append([
            row["id"], row["company"], row["job_title"], row["job_id"],
            row["work_arrangement"], row["status"],
            date.fromisoformat(submitted_on) if submitted_on else None,
        ])
        for cell in applications_sheet[applications_sheet.max_row][1:6]:
            cell.data_type = "s"
        applications_sheet.cell(applications_sheet.max_row, 7).number_format = "yyyy-mm-dd"

    history_sheet = workbook.create_sheet("Status history")
    history_sheet.append([
        "Tracker ID", "Previous status", "New status", "Confirmation date", "Recorded at (UTC)",
    ])
    for event in events:
        confirmation = event["confirmation_date"]
        history_sheet.append([
            event["application_id"], event["previous_status"], event["new_status"],
            date.fromisoformat(confirmation) if confirmation else None, event["changed_at"],
        ])
        history_sheet.cell(history_sheet.max_row, 4).number_format = "yyyy-mm-dd"

    for sheet, widths in (
        (applications_sheet, (14, 30, 53, 20, 21, 17, 18)),
        (history_sheet, (14, 22, 22, 21, 25)),
    ):
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        sheet.row_dimensions[1].height = 23
        for header in sheet[1]:
            header.fill = PatternFill("solid", fgColor="1C3E3B")
            header.font = Font(bold=True, color="FFFFFF")
            header.alignment = Alignment(vertical="center")
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(index)].width = width
        for index, cells in enumerate(sheet.iter_rows(min_row=2), start=2):
            for cell in cells:
                if index % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor="EEF5F3")
                cell.alignment = Alignment(vertical="center")

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
