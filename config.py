"""
config.py - Centralized application and MariaDB configuration.
"""
import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "hms-dev-secret-key-change-in-production")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB max upload size

    # MariaDB settings (defaults target XAMPP MariaDB on port 3307)
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3307"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "hospital_management")

    # Feature flags for upcoming modules
    ENABLE_RBAC = os.getenv("ENABLE_RBAC", "false").lower() == "true"
    ENABLE_PATIENT_PORTAL = os.getenv("ENABLE_PATIENT_PORTAL", "false").lower() == "true"
    ENABLE_EMR = os.getenv("ENABLE_EMR", "false").lower() == "true"
    ENABLE_PHARMACY = os.getenv("ENABLE_PHARMACY", "false").lower() == "true"
    ENABLE_WARDS = os.getenv("ENABLE_WARDS", "false").lower() == "true"
    ENABLE_NOTIFICATIONS = os.getenv("ENABLE_NOTIFICATIONS", "false").lower() == "true"
    ENABLE_EXPORTS = os.getenv("ENABLE_EXPORTS", "false").lower() == "true"
