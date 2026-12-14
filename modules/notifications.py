"""
modules/notifications.py - Automated Email/SMS Reminders (Planned).

Planned features:
  - Appointment reminders (24h before scheduled time)
  - Pending bill payment reminders
"""
from flask import Blueprint

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")
