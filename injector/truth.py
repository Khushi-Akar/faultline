from pathlib import Path

import psycopg

SCHEMA = Path("evaluation/schema.sql")


def connect():
    return psycopg.connect()  # truth-db details come from the PG* variables


def init():
    with connect() as conn:
        conn.execute(SCHEMA.read_text())


def active():
    with connect() as conn:
        row = conn.execute("SELECT failure FROM ground_truth WHERE cleared_at IS NULL").fetchone()
    return row[0] if row else None


def start(failure, service, category):
    with connect() as conn:
        return conn.execute("""INSERT INTO ground_truth (failure, service, category)
                               VALUES (%s, %s, %s) RETURNING run_id""",
                            (failure, service, category)).fetchone()[0]


def clear_all():
    with connect() as conn:
        conn.execute("UPDATE ground_truth SET cleared_at = now() WHERE cleared_at IS NULL")
