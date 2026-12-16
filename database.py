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

from config import Config

DB_HOST = Config.DB_HOST
DB_PORT = Config.DB_PORT
DB_USER = Config.DB_USER
DB_PASSWORD = Config.DB_PASSWORD
DB_NAME = Config.DB_NAME

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASS = "admin123"
DEFAULT_ADMIN_NAME = "System Administrator"

DEFAULT_SETTINGS = {
    "site_name": "MediCare HMS",
    "site_subtitle": "Hospital Management",
    "tagline": "Caring for you, every day",
    "currency": "₹",
    "hospital_address": "123 Healthcare Avenue, Medical District",
    "hospital_phone": "+91 98765 43210",
    "hospital_email": "contact@medicarehms.com",
    "hero_badge": "Flask + MariaDB Healthcare Platform",
    "hero_title": "Comprehensive Hospital Management System",
    "hero_description": (
        "Centralized patient records, doctor scheduling, department management, "
        "automated billing, and live MariaDB SQL analytics in one clean interface."
    ),
    "dashboard_subtitle": "Real-time hospital activity, appointments & revenue insights",
    "feature_1_title": "Patient Management",
    "feature_1_desc": "Register patients, track blood groups, contact details, and full appointment & billing history.",
    "feature_2_title": "Smart Scheduling",
    "feature_2_desc": "Book, reschedule, and track appointments with doctor availability and double-booking prevention.",
    "feature_3_title": "Billing & SQL Reports",
    "feature_3_desc": "Generate itemized bills with automatic totals, printable invoices, and live MariaDB SQL reports.",
    "show_theme_toggle": "1",
    "show_reports_menu": "1",
    "logo_path": "",
    "hero_image_path": "",
}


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


def ensure_settings():
    """Create site_settings table if missing and populate default keys."""
    conn = pymysql.connect(**_config())
    try:
        cur = conn.cursor(pymysql.cursors.Cursor)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key   VARCHAR(80) PRIMARY KEY,
                setting_value TEXT        NOT NULL,
                updated_at    TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """
        )
        for k, v in DEFAULT_SETTINGS.items():
            cur.execute(
                "INSERT IGNORE INTO site_settings (setting_key, setting_value) VALUES (%s, %s)",
                (k, v),
            )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS cms_items (
                item_id      INT AUTO_INCREMENT PRIMARY KEY,
                section      VARCHAR(50)  NOT NULL DEFAULT 'service',
                title        VARCHAR(120) NOT NULL,
                subtitle     VARCHAR(120) NULL,
                description  TEXT         NOT NULL,
                icon         VARCHAR(60)  NOT NULL DEFAULT 'bi-heart-pulse-fill',
                image_path   VARCHAR(255) NULL,
                sort_order   INT          NOT NULL DEFAULT 0,
                is_active    TINYINT(1)   NOT NULL DEFAULT 1,
                created_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()


def get_cms_items(active_only=False):
    """Return dynamic CMS items ordered by sort_order and item_id."""
    sql = "SELECT * FROM cms_items"
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY sort_order ASC, item_id ASC"
    try:
        return query_all(sql)
    except pymysql.Error:
        return []


def get_site_settings():
    """Return all site settings merged with defaults."""
    settings = dict(DEFAULT_SETTINGS)
    try:
        rows = query_all("SELECT setting_key, setting_value FROM site_settings")
        for r in rows:
            settings[r["setting_key"]] = r["setting_value"]
    except pymysql.Error:
        pass
    return settings


def save_site_settings(updates):
    """Upsert a dict of site settings into MariaDB."""
    conn = get_db()
    cur = conn.cursor()
    try:
        for k, v in updates.items():
            if k in DEFAULT_SETTINGS:
                cur.execute(
                    "INSERT INTO site_settings (setting_key, setting_value) VALUES (%s, %s) "
                    "ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)",
                    (k, str(v)),
                )
        conn.commit()
    except pymysql.Error:
        conn.rollback()
        raise
    finally:
        cur.close()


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
            ensure_settings()
            print("[setup] Done. Now run:  python app.py")
        except pymysql.Error as err:
            print("[error] Could not set up the database:", err)
            print("        Check DB_HOST / DB_PORT / DB_USER / DB_PASSWORD at the top of database.py")
    else:
        print(__doc__)
