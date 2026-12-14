"""
modules/exports.py - PDF/CSV Export & Advanced Analytics (Planned).

Planned features:
  - Printable/downloadable PDF invoices and patient summaries
  - CSV exports for patients, appointments, and billing reports
  - Interactive revenue and department utilization charts
"""
from flask import Blueprint

exports_bp = Blueprint("exports", __name__, url_prefix="/exports")
