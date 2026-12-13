"""
database.py - MariaDB connection and helper functions.

Default settings target XAMPP MariaDB (port 3307, user 'root', empty password).
You can override via environment variables DB_HOST, DB_PORT, DB_USER,
DB_PASSWORD and DB_NAME.

One-time setup from the command line (alternative to phpMyAdmin / HeidiSQL):
    python database.py --init
"""
import os
import sys

import pymysql
import pymysql.cursors
from flask import g
from werkzeug.security import generate_password_hash

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3307"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "hospital_management")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASS = "admin123"
DEFAULT_ADMIN_NAME = "System Administrator"


def _config(with_db=True):
    cfg = dict(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    if with_db:
        cfg["database"] = DB_NAME
    return cfg


# ------------------------------------------------------------------
# Per-request connection (used inside Flask routes)
# ------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = pymysql.connect(**_config())
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None and conn.open:
        conn.close()


def init_app(app):
    app.teardown_appcontext(close_db)


# ------------------------------------------------------------------
# Query helpers - ALL queries are parameterized (%s placeholders)
# ------------------------------------------------------------------
def query_all(sql, params=()):
    cur = get_db().cursor()
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()


def query_one(sql, params=()):
    cur = get_db().cursor()
    try:
        cur.execute(sql, params)
        return cur.fetchone()
    finally:
        cur.close()


def execute(sql, params=()):
    """INSERT / UPDATE / DELETE. Commits and returns (last_insert_id, affected_rows)."""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid, cur.rowcount
    except pymysql.Error:
        conn.rollback()
        raise
    finally:
        cur.close()


# ------------------------------------------------------------------
# Setup helpers (used at startup / by --init)
# ------------------------------------------------------------------
def ensure_admin():
    """Create the default admin account if the admin table is empty."""
    conn = pymysql.connect(**_config())
    try:
        cur = conn.cursor(pymysql.cursors.Cursor)
        cur.execute("SELECT COUNT(*) FROM admin")
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO admin (username, password_hash, full_name) VALUES (%s, %s, %s)",
                (DEFAULT_ADMIN_USER, generate_password_hash(DEFAULT_ADMIN_PASS), DEFAULT_ADMIN_NAME),
            )
            conn.commit()
            print(f"[setup] Default admin created -> username: {DEFAULT_ADMIN_USER}  password: {DEFAULT_ADMIN_PASS}")
        cur.close()
    finally:
        conn.close()


def run_schema():
    """Execute schema.sql (creates the database, tables, views and sample data)."""
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        lines = [ln for ln in f.read().splitlines() if not ln.strip().startswith("--")]
    statements = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]
    conn = pymysql.connect(**_config(with_db=False))
    cur = conn.cursor()
    for stmt in statements:
        cur.execute(stmt)
    conn.commit()
    cur.close()
    conn.close()
    print(f"[setup] schema.sql executed ({len(statements)} statements).")


def check_connection():
    """Return None if MariaDB + database are reachable, otherwise an error message."""
    try:
        conn = pymysql.connect(**_config())
        conn.close()
        return None
    except pymysql.Error as err:
        return str(err)


if __name__ == "__main__":
    if "--init" in sys.argv:
        try:
            run_schema()
            ensure_admin()
            print("[setup] Done. Now run:  python app.py")
        except pymysql.Error as err:
            print("[error] Could not set up the database:", err)
            print("        Check DB_HOST / DB_PORT / DB_USER / DB_PASSWORD at the top of database.py")
    else:
        print(__doc__)
