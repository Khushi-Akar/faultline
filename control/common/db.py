from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SCHEMA = Path(__file__).parent.parent / "schema.sql"


def connect():
    # host, user and password come from the PG* environment variables
    return psycopg.connect(row_factory=dict_row)


def init_db():
    with connect() as conn:
        conn.execute(SCHEMA.read_text())
