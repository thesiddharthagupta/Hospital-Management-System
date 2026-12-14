"""
modules/pharmacy.py - Pharmacy & Inventory Management (Planned).

Planned tables:
  - medicines (medicine_id PK, name, batch_no, expiry_date, stock_qty, unit_price)
  - pharmacy_sales (sale_id PK, bill_id FK, medicine_id FK, quantity, subtotal)
"""
from flask import Blueprint

pharmacy_bp = Blueprint("pharmacy", __name__, url_prefix="/pharmacy")
