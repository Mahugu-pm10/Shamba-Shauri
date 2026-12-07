"""
backend/database.py - SQLite persistence for Shamba Shauri. See the Student
Advisory Agent's database.py for the design rationale (stdlib sqlite3, no
ORM, request-scoped connection via flask.g).
"""

import json
import sqlite3
from datetime import datetime, timezone

import click
from flask import current_app, g

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS farmers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name       TEXT NOT NULL,
    phone_number    TEXT NOT NULL UNIQUE,
    county          TEXT NOT NULL,
    password_hash   TEXT NOT NULL,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assessments (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id           INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    crop                TEXT NOT NULL,
    county              TEXT NOT NULL,
    soil_type           TEXT NOT NULL,
    soil_condition      TEXT NOT NULL,
    rainfall            TEXT NOT NULL,
    temperature_c       REAL,
    irrigation          TEXT NOT NULL,
    fertilizer_applied  TEXT NOT NULL,
    planting_date       TEXT NOT NULL,
    symptoms_json       TEXT NOT NULL,
    notes               TEXT,
    created_at          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_assessments_farmer ON assessments(farmer_id);

CREATE TABLE IF NOT EXISTS chat_messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id   INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    sender      TEXT NOT NULL CHECK(sender IN ('farmer', 'advisor')),
    message     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_farmer ON chat_messages(farmer_id);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE_PATH"], detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dump_symptoms(symptom_set) -> str:
    return json.dumps(sorted(symptom_set))


def load_symptoms(symptoms_json: str) -> set:
    try:
        return set(json.loads(symptoms_json))
    except (TypeError, ValueError):
        return set()


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)

    with app.app_context():
        import os

        os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)
        init_db()

        if app.config.get("SEED_DEMO_DATA"):
            from .seed_data import seed_if_empty

            seed_if_empty(get_db())


@click.command("init-db")
def init_db_command():
    init_db()
    click.echo("Shamba Shauri database initialised.")
