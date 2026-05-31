import sqlite3
from contextlib import contextmanager

DB = "invites.db"


def conn():
    return sqlite3.connect(DB)


@contextmanager
def get_db():
    c = conn()
    try:
        yield c
    finally:
        c.close()


def init():
    with get_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            slot_text TEXT NOT NULL,
            created_by TEXT NOT NULL,
            group_name TEXT NOT NULL DEFAULT '',
            book TEXT NOT NULL DEFAULT '',
            cancelled INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS invitees (
            meeting_id INTEGER NOT NULL,
            user_id TEXT NOT NULL,
            email TEXT NOT NULL DEFAULT '',
            name TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (meeting_id, user_id)
        )""")
        try:
            db.execute("ALTER TABLE meetings ADD COLUMN group_name TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            db.execute("ALTER TABLE meetings ADD COLUMN book TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            db.execute("ALTER TABLE invitees ADD COLUMN email TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            db.execute("ALTER TABLE invitees ADD COLUMN name TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            db.execute("ALTER TABLE meetings ADD COLUMN cancelled INTEGER NOT NULL DEFAULT 0")
        except Exception:
            pass
        db.commit()
