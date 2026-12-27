import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Application configuration driven by environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "campusfind-dev-secret-change-in-prod")
    REVIEWER_PASSCODE = os.environ.get("REVIEWER_PASSCODE", "")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH",
        os.path.join(BASE_DIR, "campusfind.db"),
    )
    AUTO_SEED = os.environ.get("AUTO_SEED", "true").lower() in ("1", "true", "yes")
    APP_NAME = "CampusFind"
    UNIVERSITY_NAME = "Chanakya University"
    SCHOOL_NAME = "School of Engineering"
    COURSE_LABEL = "DSA – V Semester, B.Tech, 2026–27"
