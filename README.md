# Hospital Management System

A complete Hospital Management System for a college DBMS mini project.

- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5 (works offline, no CDN)
- **Backend:** Python Flask
- **Database:** MariaDB (via `PyMySQL`)

## Features

| Module | What you can do |
|---|---|
| Admin Login | Secure login (hashed password), session, logout |
| Dashboard | Total patients / doctors / appointments / departments, recent appointments, revenue, status chart |
| Patients | Add, view, edit, delete, search by name or ID, patient history page |
| Doctors | Add, edit, delete, specialization, availability, consultation fee, assign department |
| Departments | Add, edit, delete, assign / remove doctors |
| Appointments | Book, edit, complete, cancel, filter by status / date, double-booking and availability checks |
| Billing | Generate bill (auto total), record payment, payment status, printable invoice, totals |
| SQL & Reports | 11 live SQL queries (joins, subqueries, group by, views ...) + normalization notes |

## Project structure

```
app.py              Flask routes, validation, business rules (PyMySQL / MariaDB)
config.py           Centralized app, MariaDB, and feature-flag configuration
database.py         MariaDB connection + helper functions + setup script
schema.sql          Clean database schema (tables, indexes, views; no dummy data)
requirements.txt    Python packages (Flask, PyMySQL)
run.bat             Windows: install packages and start the app
setup_database.bat  Windows: create the database from schema.sql
modules/            Modular Blueprint scaffolds for future features:
  rbac.py             Role-Based Access Control
  patient_portal.py   Patient Portal & Online Booking
  emr.py              Electronic Medical Records & Prescriptions
  pharmacy.py         Pharmacy & Inventory Management
  wards.py            Ward & Bed Management
  notifications.py    Automated Email/SMS Reminders
  exports.py          PDF/CSV Export & Advanced Analytics
migrations/         Incremental SQL migration scripts for future schema updates
docs/               Project roadmap and technical documentation (FUTURE_PLANS.md)
tests/              Automated smoke tests (test_app.py)
templates/          HTML pages (Jinja2)
static/css/         Bootstrap, icons, style.css
static/js/          Bootstrap JS, main.js
```

## Setup (Windows)

### 1. Install the software
1. **Python 3.9+** from python.org (tick **Add Python to PATH** while installing)
2. **MariaDB** — e.g. **XAMPP** (includes `10.4.32-MariaDB`) or standalone MariaDB Server from mariadb.org

### 2. Configure MariaDB connection
`database.py` is pre-configured for XAMPP MariaDB (host `127.0.0.1`, port `3307`, user `root`, empty password `""`):

```python
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3307"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "hospital_management")
```

> If your MariaDB instance runs on the default port `3306` or uses a password, update `database.py` or set the `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` environment variables.

### 3. Create the database (choose ONE way)

**Option A: command line (recommended)**

```powershell
python -m pip install -r requirements.txt
python database.py --init
```

**Option B: phpMyAdmin / HeidiSQL / MariaDB CLI**
1. Open phpMyAdmin (or HeidiSQL / MariaDB client) and connect to your MariaDB server.
2. Import or execute `schema.sql`.
3. Refresh the schema list to verify `hospital_management` has 6 tables and 3 views.

> Running `schema.sql` again drops and re-creates the clean database (all existing data is removed; no dummy data is inserted).

### 4. Start MariaDB & run the website

Make sure MariaDB is running (for example, via XAMPP Control Panel or `mysqld.exe --defaults-file="C:\xampp\mysql\bin\my.ini" --port=3307 --console`), then run:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** in the browser. (Or double-click `run.bat`.)

### 5. Login
- Username: `admin`
- Password: `admin123`

(The admin account is created automatically the first time the app or `database.py --init` runs. Passwords are stored as hashes in the `admin` table.)

## Viewing the data in MariaDB

After using the website, open phpMyAdmin, HeidiSQL, or the MariaDB CLI and run:

```sql
USE hospital_management;
SELECT * FROM patients;
SELECT * FROM v_appointment_details;
```

All changes made on the website appear here immediately and persist across app restarts.

## Database design (6 tables)

1. `admin` (`admin_id` PK, `username`, `password_hash`, `full_name`)
2. `departments` (`dept_id` PK, `dept_name`, `location`, `description`)
3. `doctors` (`doctor_id` PK, `name`, `specialization`, `phone`, `email`, `availability`, `consultation_fee`, **`dept_id` FK**)
4. `patients` (`patient_id` PK, `name`, `age`, `gender`, `phone`, `address`, `blood_group`)
5. `appointments` (`appointment_id` PK, **`patient_id` FK**, **`doctor_id` FK**, `appointment_date`, `appointment_time`, `reason`, `status`)
6. `bills` (`bill_id` PK, **`patient_id` FK**, **`appointment_id` FK**, `charges`, `total_amount` generated column, `payment_status`, `payment_method`, `bill_date`)

Views: `v_appointment_details`, `v_bill_details`, `v_department_summary`.

Delete rules: deleting a patient or doctor also deletes their appointments (`CASCADE`); deleting a department keeps its doctors (`SET NULL`); deleting an appointment keeps its bill (`SET NULL`).

## DBMS concepts covered

`CREATE`, `INSERT`, `UPDATE`, `DELETE`, `SELECT` with `WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`, `COUNT` / `SUM` / `AVG`, `INNER JOIN`, `LEFT JOIN`, nested queries and subqueries (`IN`, `NOT IN`, scalar), primary and foreign keys, `CHECK` constraints, views, generated column, and normalization up to 3NF. Open the **SQL & Reports** page in the app to see each concept with its query and live output.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Access denied for user 'root'` | Check `DB_USER` / `DB_PASSWORD` in `database.py` (XAMPP default password is `""`) |
| `Can't connect to MySQL/MariaDB server` | MariaDB is not running, or `DB_PORT` doesn't match (check `3307` vs `3306`) |
| `Unknown database 'hospital_management'` | Run `python database.py --init` or execute `schema.sql` |
| `No module named 'flask'` / `'pymysql'` | Run `python -m pip install -r requirements.txt` |
| `python is not recognized` | Reinstall Python and tick **Add Python to PATH**, or use `py` instead of `python` |

## Future Implementation Plans

- **Role-Based Access Control (RBAC):** Dedicated logins and permissions for Doctors, Receptionists, and Patients alongside Admin.
- **Patient Portal & Online Booking:** Self-service portal for patients to book appointments, view visit history, and download bills.
- **Electronic Medical Records (EMR) & Prescriptions:** Store clinical notes, diagnoses, lab test results, and printable prescriptions linked to appointments.
- **Pharmacy & Inventory Management:** Track medicine stock, expiry dates, and automatically link medicine charges to patient billing.
- **Ward & Bed Management:** Manage inpatient admissions, room/bed availability, and automated daily room charge calculation.
- **Automated Notifications:** Email/SMS reminders for upcoming appointments and pending bill payments.
- **Export & Advanced Analytics:** Export invoices and reports as PDF/CSV and add interactive revenue, doctor utilization, and department charts.
