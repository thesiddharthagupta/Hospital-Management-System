"""
modules/wards.py - Ward & Bed Management (Planned).

Planned tables:
  - wards (ward_id PK, ward_name, dept_id FK, daily_rate)
  - beds (bed_id PK, ward_id FK, bed_number, status)
  - admissions (admission_id PK, patient_id FK, bed_id FK, admit_date, discharge_date)
"""
from flask import Blueprint

wards_bp = Blueprint("wards", __name__, url_prefix="/wards")
