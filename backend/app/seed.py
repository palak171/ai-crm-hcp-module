from app.db import SessionLocal
from app.models import HCP, Channel

SAMPLE_HCPS = [
    dict(
        name="Dr. Sarah Chen",
        specialty="Cardiology",
        institution="Mercy General Hospital",
        city="Boston, MA",
        email="s.chen@mercygeneral.example",
        phone="617-555-0142",
        preferred_channel=Channel.visit,
    ),
    dict(
        name="Dr. Raj Patel",
        specialty="Endocrinology",
        institution="Lakeside Medical Group",
        city="Chicago, IL",
        email="r.patel@lakesidemed.example",
        phone="312-555-0198",
        preferred_channel=Channel.call,
    ),
    dict(
        name="Dr. Maria Gonzalez",
        specialty="Oncology",
        institution="St. Luke's Cancer Center",
        city="Houston, TX",
        email="m.gonzalez@stlukes.example",
        phone="713-555-0176",
        preferred_channel=Channel.visit,
    ),
    dict(
        name="Dr. James Okafor",
        specialty="Neurology",
        institution="Riverside Neuroscience Institute",
        city="Seattle, WA",
        email="j.okafor@riversideneuro.example",
        phone="206-555-0133",
        preferred_channel=Channel.email,
    ),
    dict(
        name="Dr. Emily Novak",
        specialty="Rheumatology",
        institution="Prairie Health Partners",
        city="Minneapolis, MN",
        email="e.novak@prairiehealth.example",
        phone="612-555-0111",
        preferred_channel=Channel.virtual_meeting,
    ),
    dict(
        name="Dr. Daniel Kim",
        specialty="Pulmonology",
        institution="Golden Gate Medical Center",
        city="San Francisco, CA",
        email="d.kim@ggmc.example",
        phone="415-555-0187",
        preferred_channel=Channel.conference,
    ),
]


def seed_if_empty() -> None:
    db = SessionLocal()
    try:
        if db.query(HCP).count() > 0:
            return
        for row in SAMPLE_HCPS:
            db.add(HCP(**row))
        db.commit()
    finally:
        db.close()
