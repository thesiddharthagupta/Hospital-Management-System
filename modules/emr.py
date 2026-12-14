"""
modules/emr.py - Electronic Medical Records & Prescriptions (Planned).

Planned tables:
  - medical_records (record_id PK, patient_id FK, doctor_id FK, appointment_id FK, diagnosis, notes, created_at)
  - prescriptions (prescription_id PK, record_id FK, medicine_name, dosage, duration, instructions)
"""
from flask import Blueprint

emr_bp = Blueprint("emr", __name__, url_prefix="/emr")
