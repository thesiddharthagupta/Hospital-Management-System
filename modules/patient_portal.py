"""
modules/patient_portal.py - Patient Portal & Online Booking (Planned).

Planned features:
  - Patient self-registration & login
  - Online appointment booking and cancellation
  - Visit history and downloadable invoices
"""
from flask import Blueprint

patient_portal_bp = Blueprint("patient_portal", __name__, url_prefix="/portal")
