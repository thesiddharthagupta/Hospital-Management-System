# Hospital Management System

A complete Hospital Management System for a college DBMS mini project.

- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5 (works offline, no CDN)
- **Backend:** Python Flask
- **Database:** MySQL (via `mysql-connector-python`)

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
app.py            Flask routes, validation, business rules
database.py       MySQL connection + helper functions + setup script
schema.sql        Database, tables, views and sample data
requirements.txt  Python packages
run.bat           Windows: install packages and start the app
setup_database.bat Windows: create the database from schema.sql
templates/        HTML pages (Jinja2)
static/css/       Bootstrap, icons, style.css
static/js/        Bootstrap JS, main.js
```

## Setup (Windows)

### 1. Install the software
1. **Python 3.9+** from python.org (tick **Add Python to PATH** while installing)
2. **MySQL Server** and **MySQL Workbench** from dev.mysql.com/downloads (remember the `root` password you set)

### 2. Set your MySQL password
Open `database.py` and change this line to your real password:

```python
DB_PASSWORD = os.getenv("DB_PASSWORD", "your_mysql_password")
```

(Also check `DB_USER` and `DB_HOST`. Defaults are `root` and `localhost`.)

### 3. Create the database (choose ONE way)

**Option A: MySQL Workbench**
1. Open MySQL Workbench and click your local connection (usually `Local instance MySQL`, host `127.0.0.1`, port `3306`, user `root`). Enter your password.
2. Menu **File > Open SQL Script...** and select `schema.sql`.
3. Click the **lightning bolt** (Execute) button.
4. In the left **Schemas** panel click the refresh icon. You will see `hospital_management` with 6 tables and 3 views.

**Option B: command line**

    python -m pip install -r requirements.txt
    python database.py --init

> Running `schema.sql` again drops and re-creates the database (your data is replaced by the sample data).

### 4. Run the website

    python -m pip install -r requirements.txt
    python app.py

Open **http://127.0.0.1:5000** in the browser.

Or just double-click `run.bat`.

### 5. Login
- Username: `admin`
- Password: `admin123`

(The admin account is created automatically the first time the app starts. Passwords are stored as hashes in the `admin` table.)

## Viewing the data in MySQL Workbench

After using the website, open Workbench and run:

```sql
USE hospital_management;
SELECT * FROM patients;
SELECT * FROM v_appointment_details;
```

All changes made on the website appear here instantly, and stay after restarting the app.

## Database design (6 tables)

1. `admin` (admin_id PK, username, password_hash, full_name)
2. `departments` (dept_id PK, dept_name, location, description)
3. `doctors` (doctor_id PK, name, specialization, phone, email, availability, consultation_fee, **dept_id FK**)
4. `patients` (patient_id PK, name, age, gender, phone, address, blood_group)
5. `appointments` (appointment_id PK, **patient_id FK**, **doctor_id FK**, date, time, reason, status)
6. `bills` (bill_id PK, **patient_id FK**, **appointment_id FK**, charges, `total_amount` generated column, payment_status, payment_method, bill_date)

Views: `v_appointment_details`, `v_bill_details`, `v_department_summary`.

Delete rules: deleting a patient or doctor also deletes their appointments (CASCADE); deleting a department keeps its doctors (SET NULL); deleting an appointment keeps its bill (SET NULL).

## DBMS concepts covered

CREATE, INSERT, UPDATE, DELETE, SELECT with WHERE, ORDER BY, GROUP BY, HAVING, COUNT / SUM / AVG, INNER JOIN, LEFT JOIN, nested queries and subqueries (IN, NOT IN, scalar), primary and foreign keys, CHECK constraints, views, generated column, and normalization up to 3NF. Open the **SQL & Reports** page in the app to see each concept with its query and live output.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Access denied for user 'root'` | Wrong password in `database.py` |
| `Can't connect to MySQL server` | MySQL Server is not running. Start it from Windows Services (`MySQL80`) |
| `Unknown database 'hospital_management'` | Run `schema.sql` (step 3) |
| `No module named 'flask'` / `mysql` | `python -m pip install -r requirements.txt` |
| `python is not recognized` | Reinstall Python and tick **Add Python to PATH**, or use `py` instead of `python` |
