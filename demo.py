from datetime import date

from database import change_application_status, create_application
from schemas import ApplicationCreate

SAMPLES = (
    ("Aster Labs", "Backend Engineer", "remote", ("interview", "offered", "accepted")),
    ("Fern Systems", "Software Engineer", "hybrid", ("interview", "offered", "declined")),
    ("Orchard Data", "Data Engineer", "remote", ("interview", "offered")),
    ("Northline", "Platform Engineer", "on-site", ("interview",)),
    ("Cedar Works", "Backend Engineer", "hybrid", ("rejected",)),
    ("Mosaic Cloud", "Developer Tools Engineer", "remote", ("interview", "rejected")),
    ("Meadow Studio", "Full Stack Engineer", "remote", ()),
    ("Juniper Group", "Software Engineer", "hybrid", ()),
    ("Granite Research", "Systems Engineer", "on-site", None),
)


def seed_demo():
    for number, (company, title, arrangement, stages) in enumerate(SAMPLES, start=1):
        application = create_application(ApplicationCreate(
            company=company,
            job_id=f"DEMO-{number:03}",
            job_title=title,
            work_arrangement=arrangement,
        ))
        if stages is None:
            continue
        change_application_status(application["id"], "submitted", date(2026, 11, number))
        for stage in stages:
            change_application_status(application["id"], stage)
