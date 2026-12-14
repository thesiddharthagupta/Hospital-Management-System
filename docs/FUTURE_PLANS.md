# Future Implementation Plans

This document maps each planned feature to its target module under `modules/` and planned MariaDB schema additions under `migrations/`.

| Phase | Feature | Module | Planned Tables / Components |
|---|---|---|---|
| 1 | Role-Based Access Control (RBAC) | `modules/rbac.py` | `users` table (`Admin`, `Doctor`, `Receptionist`, `Patient` roles) |
| 2 | Patient Portal & Online Booking | `modules/patient_portal.py` | Self-service booking, visit history, invoice downloads |
| 3 | Electronic Medical Records (EMR) | `modules/emr.py` | `medical_records`, `prescriptions` |
| 4 | Pharmacy & Inventory Management | `modules/pharmacy.py` | `medicines`, `pharmacy_sales` (linked to `bills`) |
| 5 | Ward & Bed Management | `modules/wards.py` | `wards`, `beds`, `admissions` (auto room charges) |
| 6 | Automated Notifications | `modules/notifications.py` | Email/SMS reminders for appointments & pending bills |
| 7 | Export & Advanced Analytics | `modules/exports.py` | PDF/CSV exports and interactive revenue/department charts |
