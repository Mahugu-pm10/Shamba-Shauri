import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Config:
    SECRET_KEY = os.environ.get("SHAMBA_SECRET_KEY", "dev-secret-key-change-me-shamba-shauri")
    DATABASE_PATH = os.environ.get(
        "SHAMBA_DATABASE", os.path.join(BASE_DIR, "instance", "shamba_shauri.sqlite3")
    )
    SEED_DEMO_DATA = os.environ.get("SHAMBA_SEED_DEMO", "1") != "0"
