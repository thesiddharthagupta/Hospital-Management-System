"""
modules/rbac.py - Role-Based Access Control (Planned).

Planned roles: Admin, Doctor, Receptionist, Patient.
Planned schema changes:
  - users (user_id PK, username, password_hash, role, linked_id, is_active)
"""
from flask import Blueprint

rbac_bp = Blueprint("rbac", __name__, url_prefix="/rbac")
