"""SQLite storage. Plans and results are only ever added, never edited."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name("experiments.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS plans (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    idea TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    primary_metric TEXT NOT NULL,
    guardrails TEXT NOT NULL,
    baseline_pct REAL NOT NULL,
    min_lift_pp REAL NOT NULL,
    daily_visitors INTEGER NOT NULL,
    sample_size_per_group INTEGER NOT NULL,
    days_needed INTEGER NOT NULL,
    decision_rule TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY,
    plan_id INTEGER NOT NULL REFERENCES plans(id),
    created_at TEXT NOT NULL,
    control_visitors INTEGER NOT NULL,
    control_conversions INTEGER NOT NULL,
    treatment_visitors INTEGER NOT NULL,
    treatment_conversions INTEGER NOT NULL,
    decision TEXT,
    lift_pp REAL,
    ci_low_pp REAL,
    ci_high_pp REAL,
    p_value REAL,
    warning TEXT
);
"""


@contextmanager
def connect():
    """Open the database, save on success, undo on error, always close."""
    conn = sqlite3.connect(os.environ.get("EXPERIMENT_DB", str(DEFAULT_PATH)))
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        with conn:
            yield conn
    finally:
        conn.close()


def insert(conn, table, values):
    """Add a row and return it. Table and column names come from our code, never from users."""
    values = {"created_at": datetime.now(timezone.utc).isoformat(), **values}
    columns = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    cursor = conn.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({marks})", list(values.values()))
    return dict(conn.execute(f"SELECT * FROM {table} WHERE id = ?", (cursor.lastrowid,)).fetchone())


def list_plans(conn):
    return [dict(row) for row in conn.execute("SELECT * FROM plans ORDER BY id DESC")]


def get_plan(conn, plan_id):
    row = conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
    return dict(row) if row else None


def get_result(conn, plan_id, result_id):
    row = conn.execute(
        "SELECT * FROM results WHERE id = ? AND plan_id = ?", (result_id, plan_id)).fetchone()
    return dict(row) if row else None


def list_results(conn, plan_id):
    return [dict(row) for row in conn.execute(
        "SELECT * FROM results WHERE plan_id = ? ORDER BY id DESC", (plan_id,))]
