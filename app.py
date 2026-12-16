"""
Hospital Management System - Flask backend (MariaDB)
Run:  python app.py      then open  http://127.0.0.1:5000
"""
import os
import re
import sys
import uuid
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

import pymysql
from jinja2 import Undefined
from flask import (Flask, flash, redirect, render_template, request, session,
                   url_for)
from pymysql.constants.ER import DUP_ENTRY as ER_DUP_ENTRY, NO_REFERENCED_ROW_2 as ER_NO_REFERENCED_ROW_2
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import database as db
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

UPLOAD_DIR = os.path.join(app.root_path, "static", "uploads")
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def _save_uploaded_image(file_storage, prefix="img"):
    """Validate and save an uploaded image under static/uploads/; return relative static path or None."""
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_IMAGE_EXTS:
        raise ValueError("Only PNG, JPG, JPEG, WEBP, and GIF images are allowed.")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    unique_name = f"{prefix}_{uuid.uuid4().hex[:10]}{ext}"
    file_storage.save(os.path.join(UPLOAD_DIR, unique_name))
    return f"uploads/{unique_name}"

# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------
GENDERS = ("Male", "Female", "Other")
BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
AVAILABILITY = ("Available", "Not Available", "On Leave")
APPT_STATUS = ("Scheduled", "Completed", "Cancelled")
PAY_STATUS = ("Paid", "Pending")
PAY_METHODS = ("Cash", "Card", "UPI", "Insurance")

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'\-]{1,99}$")
PHONE_RE = re.compile(r"^\d{10}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.context_processor
def inject_constants():
    return dict(GENDERS=GENDERS, BLOOD_GROUPS=BLOOD_GROUPS, AVAILABILITY=AVAILABILITY,
                APPT_STATUS=APPT_STATUS, PAY_STATUS=PAY_STATUS, PAY_METHODS=PAY_METHODS,
                today=date.today().isoformat(), site=db.get_site_settings())


# ------------------------------------------------------------------
# Template filters
# ------------------------------------------------------------------
@app.template_filter("money")
def money(v):
    return "{:,.2f}".format(Decimal(v or 0))


@app.template_filter("pid")
def pid(v):
    return f"P{int(v):03d}"


@app.template_filter("did")
def did(v):
    return f"D{int(v):03d}"


@app.template_filter("aid")
def aid(v):
    return f"A{int(v):04d}"


@app.template_filter("bid")
def bid(v):
    return f"B{int(v):04d}"


@app.template_filter("fdate")
def fdate(v):
    if isinstance(v, Undefined):
        return ""
    if isinstance(v, (date, datetime)):
        return v.strftime("%d %b %Y")
    return v or ""


@app.template_filter("iso")
def iso(v):
    if isinstance(v, Undefined):
        return ""
    if isinstance(v, (date, datetime)):
        return v.strftime("%Y-%m-%d")
    return v or ""


def _hm(v):
    if isinstance(v, timedelta):
        secs = int(v.total_seconds())
        return secs // 3600, (secs % 3600) // 60
    if isinstance(v, time):
        return v.hour, v.minute
    parts = str(v).split(":")
    return int(parts[0]), int(parts[1])


@app.template_filter("ftime")
def ftime(v):
    if v is None or isinstance(v, Undefined) or v == "":
        return ""
    h, m = _hm(v)
    return f"{(h % 12) or 12:02d}:{m:02d} {'AM' if h < 12 else 'PM'}"


@app.template_filter("tval")
def tval(v):
    if v is None or isinstance(v, Undefined) or v == "":
        return ""
    h, m = _hm(v)
    return f"{h:02d}:{m:02d}"


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def db_error_message(err):
    errno = err.args[0] if err.args else None
    msg = err.args[1] if len(err.args) > 1 else str(err)
    if errno == ER_DUP_ENTRY:
        return "A record with the same unique value (such as email or department name) already exists."
    if errno == ER_NO_REFERENCED_ROW_2:
        return "The selected related record does not exist."
    return f"Database error: {msg}"


def show_errors(errors):
    for e in errors:
        flash(e, "danger")


def parse_money(value, label, errors, max_value=9_999_999):
    value = (value or "").strip() or "0"
    try:
        d = Decimal(value)
    except InvalidOperation:
        errors.append(f"{label} must be a number.")
        return Decimal(0)
    if d < 0 or d > max_value:
        errors.append(f"{label} must be between 0 and {max_value:,}.")
    return d.quantize(Decimal("0.01"))


def parse_int(value):
    value = (value or "").strip()
    return int(value) if value.isdigit() else None


def parse_date(value):
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_time(value):
    try:
        return datetime.strptime((value or "").strip(), "%H:%M").time()
    except ValueError:
        return None


def id_from_search(q):
    digits = re.sub(r"\D", "", q)
    return int(digits) if digits else -1


@app.errorhandler(pymysql.Error)
def handle_db_error(err):
    return render_template("error.html", message=db_error_message(err)), 500


# ------------------------------------------------------------------
# Authentication
# ------------------------------------------------------------------
@app.before_request
def require_login():
    if request.endpoint in ("index", "login", "static") or request.endpoint is None:
        return None
    if "admin_id" not in session:
        return redirect(url_for("login"))
    return None


@app.route("/index")
def index():
    cms_items = db.get_cms_items(active_only=True)
    try:
        dept_count = db.query_one("SELECT COUNT(*) AS n FROM departments")["n"]
        doctor_count = db.query_one("SELECT COUNT(*) AS n FROM doctors")["n"]
        available_doctors = db.query_one(
            "SELECT COUNT(*) AS n FROM doctors WHERE availability = 'Available'"
        )["n"]
        departments = db.query_all(
            "SELECT dept_name, location, doctor_count FROM v_department_summary "
            "ORDER BY doctor_count DESC, dept_name LIMIT 6"
        )
    except pymysql.Error:
        dept_count = doctor_count = available_doctors = 0
        departments = []
    return render_template(
        "index.html",
        cms_items=cms_items,
        pub_stats={
            "departments": dept_count,
            "doctors": doctor_count,
            "available": available_doctors,
        },
        pub_departments=departments,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = db.query_one("SELECT * FROM admin WHERE username = %s", (username,))
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["admin_id"]
            session["admin_name"] = admin["full_name"]
            flash(f"Welcome back, {admin['full_name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/admin", methods=["GET", "POST"])
def admin_settings():
    db.ensure_settings()
    if request.method == "POST":
        updates = {}
        for key in db.DEFAULT_SETTINGS:
            if key in ("show_theme_toggle", "show_reports_menu"):
                updates[key] = "1" if request.form.get(key) == "1" else "0"
            elif key in request.form:
                updates[key] = request.form.get(key, "").strip()

        try:
            if request.form.get("clear_logo") == "1":
                updates["logo_path"] = ""
            logo_saved = _save_uploaded_image(request.files.get("logo_file"), "logo")
            if logo_saved:
                updates["logo_path"] = logo_saved

            if request.form.get("clear_hero_image") == "1":
                updates["hero_image_path"] = ""
            hero_saved = _save_uploaded_image(request.files.get("hero_image_file"), "hero")
            if hero_saved:
                updates["hero_image_path"] = hero_saved
        except ValueError as err:
            flash(str(err), "danger")
            return redirect(url_for("admin_settings"))

        db.save_site_settings(updates)
        flash("Site settings saved! Changes are live across the website.", "success")
        return redirect(url_for("admin_settings"))
    admin = db.query_one(
        "SELECT admin_id, username, full_name FROM admin WHERE admin_id = %s",
        (session["admin_id"],),
    )
    cms_items = db.get_cms_items(active_only=False)
    return render_template("admin_settings.html", admin=admin, cms_items=cms_items)


@app.route("/admin/cms/add", methods=["POST"])
def admin_cms_add():
    db.ensure_settings()
    title = request.form.get("title", "").strip()
    subtitle = request.form.get("subtitle", "").strip() or None
    description = request.form.get("description", "").strip()
    section = request.form.get("section", "service").strip() or "service"
    icon = request.form.get("icon", "bi-heart-pulse-fill").strip() or "bi-heart-pulse-fill"
    sort_order = parse_int(request.form.get("sort_order")) or 0
    is_active = 1 if request.form.get("is_active") == "1" else 0

    if not title or not description:
        flash("Title and description are required for a public section item.", "danger")
        return redirect(url_for("admin_settings"))

    try:
        image_path = _save_uploaded_image(request.files.get("image_file"), "cms")
    except ValueError as err:
        flash(str(err), "danger")
        return redirect(url_for("admin_settings"))

    db.execute(
        "INSERT INTO cms_items (section, title, subtitle, description, icon, image_path, sort_order, is_active) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (section, title, subtitle, description, icon, image_path, sort_order, is_active),
    )
    flash(f"Added '{title}' to the public website.", "success")
    return redirect(url_for("admin_settings"))


@app.route("/admin/cms/<int:id>/edit", methods=["POST"])
def admin_cms_edit(id):
    item = db.query_one("SELECT * FROM cms_items WHERE item_id = %s", (id,))
    if not item:
        flash("Content item not found.", "warning")
        return redirect(url_for("admin_settings"))

    title = request.form.get("title", "").strip()
    subtitle = request.form.get("subtitle", "").strip() or None
    description = request.form.get("description", "").strip()
    section = request.form.get("section", item["section"]).strip() or "service"
    icon = request.form.get("icon", item["icon"]).strip() or "bi-heart-pulse-fill"
    sort_order = parse_int(request.form.get("sort_order"))
    if sort_order is None:
        sort_order = item["sort_order"]
    is_active = 1 if request.form.get("is_active") == "1" else 0

    if not title or not description:
        flash("Title and description are required.", "danger")
        return redirect(url_for("admin_settings"))

    image_path = item["image_path"]
    if request.form.get("clear_image") == "1":
        image_path = None
    try:
        uploaded = _save_uploaded_image(request.files.get("image_file"), "cms")
        if uploaded:
            image_path = uploaded
    except ValueError as err:
        flash(str(err), "danger")
        return redirect(url_for("admin_settings"))

    db.execute(
        "UPDATE cms_items SET section=%s, title=%s, subtitle=%s, description=%s, "
        "icon=%s, image_path=%s, sort_order=%s, is_active=%s WHERE item_id=%s",
        (section, title, subtitle, description, icon, image_path, sort_order, is_active, id),
    )
    flash(f"Updated '{title}'.", "success")
    return redirect(url_for("admin_settings"))


@app.route("/admin/cms/<int:id>/delete", methods=["POST"])
def admin_cms_delete(id):
    db.execute("DELETE FROM cms_items WHERE item_id = %s", (id,))
    flash("Content item deleted.", "info")
    return redirect(url_for("admin_settings"))


@app.route("/admin/profile", methods=["POST"])
def admin_profile():
    full_name = request.form.get("full_name", "").strip()
    username = request.form.get("username", "").strip()
    new_password = request.form.get("new_password", "")
    errors = []
    if not full_name:
        errors.append("Full name is required.")
    if not username or len(username) < 3:
        errors.append("Username must be at least 3 characters.")
    if new_password and len(new_password) < 6:
        errors.append("New password must be at least 6 characters.")
    if errors:
        show_errors(errors)
        return redirect(url_for("admin_settings"))

    try:
        if new_password:
            db.execute(
                "UPDATE admin SET full_name = %s, username = %s, password_hash = %s WHERE admin_id = %s",
                (full_name, username, generate_password_hash(new_password), session["admin_id"]),
            )
        else:
            db.execute(
                "UPDATE admin SET full_name = %s, username = %s WHERE admin_id = %s",
                (full_name, username, session["admin_id"]),
            )
        session["admin_name"] = full_name
        flash("Admin profile updated successfully.", "success")
    except pymysql.Error as err:
        flash(db_error_message(err), "danger")
    return redirect(url_for("admin_settings"))


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------
@app.route("/")
def dashboard():
    one = lambda sql: db.query_one(sql)["n"]
    stats = {
        "patients": one("SELECT COUNT(*) AS n FROM patients"),
        "doctors": one("SELECT COUNT(*) AS n FROM doctors"),
        "appointments": one("SELECT COUNT(*) AS n FROM appointments"),
        "departments": one("SELECT COUNT(*) AS n FROM departments"),
        "today": one("SELECT COUNT(*) AS n FROM appointments "
                     "WHERE appointment_date = CURDATE() AND status = 'Scheduled'"),
        "available": one("SELECT COUNT(*) AS n FROM doctors WHERE availability = 'Available'"),
    }
    money_row = db.query_one(
        "SELECT COALESCE(SUM(CASE WHEN payment_status='Paid' THEN total_amount END),0) AS paid, "
        "COALESCE(SUM(CASE WHEN payment_status='Pending' THEN total_amount END),0) AS pending "
        "FROM bills")
    recent = db.query_all("SELECT * FROM v_appointment_details ORDER BY appointment_id DESC LIMIT 6")
    recent_patients = db.query_all("SELECT * FROM patients ORDER BY patient_id DESC LIMIT 5")
    by_status = db.query_all("SELECT status, COUNT(*) AS n FROM appointments GROUP BY status")
    status_counts = {s: 0 for s in APPT_STATUS}
    status_counts.update({r["status"]: r["n"] for r in by_status})
    dept_stats = db.query_all("SELECT dept_name, doctor_count FROM v_department_summary "
                              "ORDER BY doctor_count DESC, dept_name")

    # Weekly & Monthly activity for dashboard charts
    days_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    wk_rows = db.query_all(
        "SELECT WEEKDAY(appointment_date) AS wd, COUNT(*) AS n "
        "FROM appointments "
        "WHERE appointment_date >= DATE_SUB(CURDATE(), INTERVAL 6 DAY) "
        "GROUP BY WEEKDAY(appointment_date)"
    )
    wk_map = {r["wd"]: r["n"] for r in wk_rows}
    weekly_series = [{"label": days_labels[i], "value": int(wk_map.get(i, 0))} for i in range(7)]

    today = date.today()
    month_keys = []
    for offset in range(5, -1, -1):
        m = (today.month - 1 - offset) % 12 + 1
        y = today.year + ((today.month - 1 - offset) // 12)
        month_keys.append((f"{y:04d}-{m:02d}", date(y, m, 1).strftime("%b")))

    mo_rows = db.query_all(
        "SELECT DATE_FORMAT(appointment_date, '%%Y-%%m') AS ym, COUNT(*) AS n "
        "FROM appointments GROUP BY ym"
    )
    mo_map = {r["ym"]: int(r["n"]) for r in mo_rows}
    monthly_series = [{"label": lbl, "value": mo_map.get(ym, 0)} for ym, lbl in month_keys]

    rev_rows = db.query_all(
        "SELECT DATE_FORMAT(bill_date, '%%Y-%%m') AS ym, "
        "COALESCE(SUM(CASE WHEN payment_status='Paid' THEN total_amount END),0) AS paid, "
        "COALESCE(SUM(CASE WHEN payment_status='Pending' THEN total_amount END),0) AS pending "
        "FROM bills GROUP BY ym"
    )
    rev_map = {r["ym"]: r for r in rev_rows}
    revenue_series = [
        {
            "label": lbl,
            "paid": float(rev_map[ym]["paid"]) if ym in rev_map else 0.0,
            "pending": float(rev_map[ym]["pending"]) if ym in rev_map else 0.0,
        }
        for ym, lbl in month_keys
    ]

    # 5-day mini calendar strip centered on today
    cal_days = [
        {
            "day": (today + timedelta(days=d)).strftime("%a"),
            "num": (today + timedelta(days=d)).strftime("%d"),
            "iso": (today + timedelta(days=d)).isoformat(),
            "is_today": d == 0,
        }
        for d in range(-2, 3)
    ]

    return render_template(
        "dashboard.html",
        stats=stats,
        money=money_row,
        recent=recent,
        recent_patients=recent_patients,
        status_counts=status_counts,
        dept_stats=dept_stats,
        weekly_series=weekly_series,
        monthly_series=monthly_series,
        revenue_series=revenue_series,
        cal_days=cal_days,
        current_month=today.strftime("%B %Y"),
    )


# ------------------------------------------------------------------
# Patients
# ------------------------------------------------------------------
def clean_patient(f):
    d = {k: (f.get(k) or "").strip() for k in
         ("name", "age", "gender", "phone", "address", "blood_group")}
    errors = []
    if not NAME_RE.match(d["name"]):
        errors.append("Enter a valid name (letters only, at least 2 characters).")
    if not (d["age"].isdigit() and 0 <= int(d["age"]) <= 120):
        errors.append("Age must be a number between 0 and 120.")
    if d["gender"] not in GENDERS:
        errors.append("Select a gender.")
    if not PHONE_RE.match(d["phone"]):
        errors.append("Phone number must be exactly 10 digits.")
    if not (5 <= len(d["address"]) <= 255):
        errors.append("Address must be between 5 and 255 characters.")
    if d["blood_group"] not in BLOOD_GROUPS:
        errors.append("Select a blood group.")
    return d, errors


@app.route("/patients")
def patients():
    q = request.args.get("q", "").strip()
    if q:
        rows = db.query_all(
            "SELECT * FROM patients WHERE name LIKE %s OR patient_id = %s ORDER BY patient_id DESC",
            (f"%{q}%", id_from_search(q)))
    else:
        rows = db.query_all("SELECT * FROM patients ORDER BY patient_id DESC")
    return render_template("patients.html", patients=rows, q=q)


@app.route("/patients/add", methods=["GET", "POST"])
def add_patient():
    if request.method == "POST":
        d, errors = clean_patient(request.form)
        if not errors:
            try:
                new_id, _ = db.execute(
                    "INSERT INTO patients (name, age, gender, phone, address, blood_group) "
                    "VALUES (%s,%s,%s,%s,%s,%s)",
                    (d["name"], int(d["age"]), d["gender"], d["phone"], d["address"], d["blood_group"]))
                flash(f"Patient added successfully (ID {pid(new_id)}).", "success")
                return redirect(url_for("patients"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("patient_form.html", item=request.form, edit=False)
    return render_template("patient_form.html", item=None, edit=False)


@app.route("/patients/<int:id>")
def patient_detail(id):
    patient = db.query_one("SELECT * FROM patients WHERE patient_id = %s", (id,))
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients"))
    appts = db.query_all("SELECT * FROM v_appointment_details WHERE patient_id = %s "
                         "ORDER BY appointment_date DESC, appointment_time DESC", (id,))
    bills = db.query_all("SELECT * FROM v_bill_details WHERE patient_id = %s ORDER BY bill_id DESC", (id,))
    return render_template("patient_detail.html", patient=patient, appts=appts, bills=bills)


@app.route("/patients/<int:id>/edit", methods=["GET", "POST"])
def edit_patient(id):
    patient = db.query_one("SELECT * FROM patients WHERE patient_id = %s", (id,))
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients"))
    if request.method == "POST":
        d, errors = clean_patient(request.form)
        if not errors:
            try:
                db.execute(
                    "UPDATE patients SET name=%s, age=%s, gender=%s, phone=%s, address=%s, blood_group=%s "
                    "WHERE patient_id=%s",
                    (d["name"], int(d["age"]), d["gender"], d["phone"], d["address"], d["blood_group"], id))
                flash("Patient updated successfully.", "success")
                return redirect(url_for("patients"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("patient_form.html", item=request.form, edit=True, pid_=id)
    return render_template("patient_form.html", item=patient, edit=True, pid_=id)


@app.route("/patients/<int:id>/delete", methods=["POST"])
def delete_patient(id):
    _, n = db.execute("DELETE FROM patients WHERE patient_id = %s", (id,))
    flash("Patient deleted (along with their appointments and bills)." if n else "Patient not found.",
          "success" if n else "danger")
    return redirect(url_for("patients"))


# ------------------------------------------------------------------
# Doctors
# ------------------------------------------------------------------
def clean_doctor(f):
    d = {k: (f.get(k) or "").strip() for k in
         ("name", "specialization", "phone", "email", "dept_id", "availability", "consultation_fee")}
    errors = []
    if not NAME_RE.match(d["name"]):
        errors.append("Enter a valid doctor name (letters only, at least 2 characters).")
    if not (2 <= len(d["specialization"]) <= 100):
        errors.append("Specialization must be between 2 and 100 characters.")
    if not PHONE_RE.match(d["phone"]):
        errors.append("Phone number must be exactly 10 digits.")
    if d["email"] and not EMAIL_RE.match(d["email"]):
        errors.append("Enter a valid email address.")
    if d["availability"] not in AVAILABILITY:
        errors.append("Select an availability status.")
    d["fee"] = parse_money(d["consultation_fee"], "Consultation fee", errors, 100000)
    d["dept"] = parse_int(d["dept_id"])
    return d, errors


def department_options():
    return db.query_all("SELECT dept_id, dept_name FROM departments ORDER BY dept_name")


@app.route("/doctors")
def doctors():
    q = request.args.get("q", "").strip()
    avail = request.args.get("availability", "").strip()
    sql = ("SELECT d.*, dep.dept_name FROM doctors d "
           "LEFT JOIN departments dep ON d.dept_id = dep.dept_id WHERE 1=1")
    params = []
    if q:
        sql += " AND (d.name LIKE %s OR d.specialization LIKE %s OR d.doctor_id = %s)"
        params += [f"%{q}%", f"%{q}%", id_from_search(q)]
    if avail in AVAILABILITY:
        sql += " AND d.availability = %s"
        params.append(avail)
    sql += " ORDER BY d.name"
    return render_template("doctors.html", doctors=db.query_all(sql, params), q=q, avail=avail)


def doctor_values(d):
    return (d["name"], d["specialization"], d["phone"], d["email"] or None,
            d["availability"], d["fee"], d["dept"])


@app.route("/doctors/add", methods=["GET", "POST"])
def add_doctor():
    if request.method == "POST":
        d, errors = clean_doctor(request.form)
        if not errors:
            try:
                db.execute(
                    "INSERT INTO doctors (name, specialization, phone, email, availability, "
                    "consultation_fee, dept_id) VALUES (%s,%s,%s,%s,%s,%s,%s)", doctor_values(d))
                flash("Doctor added successfully.", "success")
                return redirect(url_for("doctors"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("doctor_form.html", item=request.form, edit=False, depts=department_options())
    return render_template("doctor_form.html", item=None, edit=False, depts=department_options())


@app.route("/doctors/<int:id>/edit", methods=["GET", "POST"])
def edit_doctor(id):
    doctor = db.query_one("SELECT * FROM doctors WHERE doctor_id = %s", (id,))
    if not doctor:
        flash("Doctor not found.", "danger")
        return redirect(url_for("doctors"))
    if request.method == "POST":
        d, errors = clean_doctor(request.form)
        if not errors:
            try:
                db.execute(
                    "UPDATE doctors SET name=%s, specialization=%s, phone=%s, email=%s, availability=%s, "
                    "consultation_fee=%s, dept_id=%s WHERE doctor_id=%s", doctor_values(d) + (id,))
                flash("Doctor updated successfully.", "success")
                return redirect(url_for("doctors"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("doctor_form.html", item=request.form, edit=True, did_=id, depts=department_options())
    return render_template("doctor_form.html", item=doctor, edit=True, did_=id, depts=department_options())


@app.route("/doctors/<int:id>/delete", methods=["POST"])
def delete_doctor(id):
    _, n = db.execute("DELETE FROM doctors WHERE doctor_id = %s", (id,))
    flash("Doctor deleted (along with their appointments)." if n else "Doctor not found.",
          "success" if n else "danger")
    return redirect(url_for("doctors"))


# ------------------------------------------------------------------
# Departments
# ------------------------------------------------------------------
def clean_department(f):
    d = {k: (f.get(k) or "").strip() for k in ("dept_name", "location", "description")}
    errors = []
    if not (2 <= len(d["dept_name"]) <= 100):
        errors.append("Department name must be between 2 and 100 characters.")
    if len(d["location"]) > 100:
        errors.append("Location can have at most 100 characters.")
    if len(d["description"]) > 255:
        errors.append("Description can have at most 255 characters.")
    return d, errors


@app.route("/departments")
def departments():
    rows = db.query_all("SELECT * FROM v_department_summary ORDER BY dept_name")
    return render_template("departments.html", departments=rows)


@app.route("/departments/add", methods=["GET", "POST"])
def add_department():
    if request.method == "POST":
        d, errors = clean_department(request.form)
        if not errors:
            try:
                db.execute("INSERT INTO departments (dept_name, location, description) VALUES (%s,%s,%s)",
                           (d["dept_name"], d["location"] or None, d["description"] or None))
                flash("Department added successfully.", "success")
                return redirect(url_for("departments"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("department_form.html", item=request.form, edit=False)
    return render_template("department_form.html", item=None, edit=False)


@app.route("/departments/<int:id>")
def department_detail(id):
    dept = db.query_one("SELECT * FROM v_department_summary WHERE dept_id = %s", (id,))
    if not dept:
        flash("Department not found.", "danger")
        return redirect(url_for("departments"))
    members = db.query_all("SELECT * FROM doctors WHERE dept_id = %s ORDER BY name", (id,))
    others = db.query_all(
        "SELECT d.doctor_id, d.name, d.specialization, dep.dept_name FROM doctors d "
        "LEFT JOIN departments dep ON d.dept_id = dep.dept_id "
        "WHERE d.dept_id IS NULL OR d.dept_id <> %s ORDER BY d.name", (id,))
    return render_template("department_detail.html", dept=dept, members=members, others=others)


@app.route("/departments/<int:id>/assign", methods=["POST"])
def assign_doctor(id):
    doctor_id = parse_int(request.form.get("doctor_id"))
    if doctor_id is None:
        flash("Select a doctor to assign.", "danger")
    else:
        _, n = db.execute("UPDATE doctors SET dept_id = %s WHERE doctor_id = %s", (id, doctor_id))
        flash("Doctor assigned to the department." if n else "Doctor not found.",
              "success" if n else "danger")
    return redirect(url_for("department_detail", id=id))


@app.route("/departments/<int:id>/unassign/<int:doctor_id>", methods=["POST"])
def unassign_doctor(id, doctor_id):
    db.execute("UPDATE doctors SET dept_id = NULL WHERE doctor_id = %s AND dept_id = %s", (doctor_id, id))
    flash("Doctor removed from the department.", "success")
    return redirect(url_for("department_detail", id=id))


@app.route("/departments/<int:id>/edit", methods=["GET", "POST"])
def edit_department(id):
    dept = db.query_one("SELECT * FROM departments WHERE dept_id = %s", (id,))
    if not dept:
        flash("Department not found.", "danger")
        return redirect(url_for("departments"))
    if request.method == "POST":
        d, errors = clean_department(request.form)
        if not errors:
            try:
                db.execute("UPDATE departments SET dept_name=%s, location=%s, description=%s WHERE dept_id=%s",
                           (d["dept_name"], d["location"] or None, d["description"] or None, id))
                flash("Department updated successfully.", "success")
                return redirect(url_for("departments"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("department_form.html", item=request.form, edit=True, dept_id_=id)
    return render_template("department_form.html", item=dept, edit=True, dept_id_=id)


@app.route("/departments/<int:id>/delete", methods=["POST"])
def delete_department(id):
    _, n = db.execute("DELETE FROM departments WHERE dept_id = %s", (id,))
    flash("Department deleted. Its doctors are now unassigned." if n else "Department not found.",
          "success" if n else "danger")
    return redirect(url_for("departments"))


# ------------------------------------------------------------------
# Appointments
# ------------------------------------------------------------------
def appointment_form_data():
    patients_ = db.query_all("SELECT patient_id, name, phone FROM patients ORDER BY name")
    doctors_ = db.query_all(
        "SELECT d.doctor_id, d.name, d.specialization, d.availability, dep.dept_name "
        "FROM doctors d LEFT JOIN departments dep ON d.dept_id = dep.dept_id ORDER BY d.name")
    return patients_, doctors_


def validate_appointment(f, appt_id=None, creating=True, old_doctor_id=None):
    d = {k: (f.get(k) or "").strip() for k in
         ("patient_id", "doctor_id", "appointment_date", "appointment_time", "reason", "status")}
    errors = []
    patient_id, doctor_id = parse_int(d["patient_id"]), parse_int(d["doctor_id"])
    a_date, a_time = parse_date(d["appointment_date"]), parse_time(d["appointment_time"])
    status = d["status"] or "Scheduled"

    if patient_id is None or not db.query_one("SELECT 1 AS ok FROM patients WHERE patient_id=%s", (patient_id,)):
        errors.append("Select a valid patient.")
    doctor = None
    if doctor_id is not None:
        doctor = db.query_one("SELECT * FROM doctors WHERE doctor_id=%s", (doctor_id,))
    if not doctor:
        errors.append("Select a valid doctor.")
    if a_date is None:
        errors.append("Select a valid appointment date.")
    elif creating and a_date < date.today():
        errors.append("Appointment date cannot be in the past.")
    if a_time is None:
        errors.append("Select a valid appointment time.")
    if len(d["reason"]) > 255:
        errors.append("Reason can have at most 255 characters.")
    if status not in APPT_STATUS:
        errors.append("Select a valid status.")

    if doctor and status == "Scheduled" and doctor["availability"] != "Available" \
            and (creating or doctor_id != old_doctor_id):
        errors.append(f"{doctor['name']} is currently '{doctor['availability']}' and cannot take new appointments.")

    if not errors and status != "Cancelled":
        clash = db.query_one(
            "SELECT 1 AS ok FROM appointments WHERE doctor_id=%s AND appointment_date=%s "
            "AND appointment_time=%s AND status <> 'Cancelled' AND appointment_id <> %s",
            (doctor_id, a_date, a_time, appt_id or 0))
        if clash:
            errors.append("This doctor already has an appointment at the selected date and time.")
    clean = (patient_id, doctor_id, a_date, a_time, d["reason"] or None, status)
    return clean, errors


@app.route("/appointments")
def appointments():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    on_date = request.args.get("date", "").strip()
    sql = "SELECT * FROM v_appointment_details WHERE 1=1"
    params = []
    if q:
        sql += " AND (patient_name LIKE %s OR doctor_name LIKE %s OR appointment_id = %s)"
        params += [f"%{q}%", f"%{q}%", id_from_search(q)]
    if status in APPT_STATUS:
        sql += " AND status = %s"
        params.append(status)
    if parse_date(on_date):
        sql += " AND appointment_date = %s"
        params.append(on_date)
    sql += " ORDER BY appointment_date DESC, appointment_time DESC"
    return render_template("appointments.html", appointments=db.query_all(sql, params),
                           q=q, status=status, on_date=on_date)


@app.route("/appointments/add", methods=["GET", "POST"])
def add_appointment():
    patients_, doctors_ = appointment_form_data()
    if request.method == "POST":
        clean, errors = validate_appointment(request.form, creating=True)
        if not errors:
            try:
                db.execute(
                    "INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, "
                    "reason, status) VALUES (%s,%s,%s,%s,%s,%s)", clean)
                flash("Appointment booked successfully.", "success")
                return redirect(url_for("appointments"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("appointment_form.html", item=request.form, edit=False,
                               patients=patients_, doctors=doctors_)
    prefill = {"patient_id": request.args.get("patient_id", ""), "appointment_date": date.today().isoformat()}
    return render_template("appointment_form.html", item=prefill, edit=False,
                           patients=patients_, doctors=doctors_)


@app.route("/appointments/<int:id>/edit", methods=["GET", "POST"])
def edit_appointment(id):
    appt = db.query_one("SELECT * FROM appointments WHERE appointment_id = %s", (id,))
    if not appt:
        flash("Appointment not found.", "danger")
        return redirect(url_for("appointments"))
    patients_, doctors_ = appointment_form_data()
    if request.method == "POST":
        clean, errors = validate_appointment(request.form, appt_id=id, creating=False,
                                             old_doctor_id=appt["doctor_id"])
        if not errors:
            try:
                db.execute(
                    "UPDATE appointments SET patient_id=%s, doctor_id=%s, appointment_date=%s, "
                    "appointment_time=%s, reason=%s, status=%s WHERE appointment_id=%s", clean + (id,))
                flash("Appointment updated successfully.", "success")
                return redirect(url_for("appointments"))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("appointment_form.html", item=request.form, edit=True, appt_id=id,
                               patients=patients_, doctors=doctors_)
    return render_template("appointment_form.html", item=appt, edit=True, appt_id=id,
                           patients=patients_, doctors=doctors_)


@app.route("/appointments/<int:id>/status", methods=["POST"])
def appointment_status(id):
    status = request.form.get("status", "")
    if status not in APPT_STATUS:
        flash("Invalid status.", "danger")
    else:
        _, n = db.execute("UPDATE appointments SET status=%s WHERE appointment_id=%s", (status, id))
        flash(f"Appointment marked as {status}." if n else "Appointment not found or status unchanged.",
              "success" if n else "info")
    return redirect(request.referrer or url_for("appointments"))


@app.route("/appointments/<int:id>/delete", methods=["POST"])
def delete_appointment(id):
    _, n = db.execute("DELETE FROM appointments WHERE appointment_id = %s", (id,))
    flash("Appointment deleted." if n else "Appointment not found.", "success" if n else "danger")
    return redirect(url_for("appointments"))


# ------------------------------------------------------------------
# Billing
# ------------------------------------------------------------------
def bill_form_data():
    patients_ = db.query_all("SELECT patient_id, name FROM patients ORDER BY name")
    appts = db.query_all("SELECT appointment_id, patient_id, patient_name, doctor_name, appointment_date, "
                         "consultation_fee FROM v_appointment_details WHERE status <> 'Cancelled' "
                         "ORDER BY appointment_id DESC")
    return patients_, appts


def clean_bill(f):
    errors = []
    patient_id = parse_int(f.get("patient_id"))
    appt_id = parse_int(f.get("appointment_id"))
    if patient_id is None or not db.query_one("SELECT 1 AS ok FROM patients WHERE patient_id=%s", (patient_id,)):
        errors.append("Select a valid patient.")
    if appt_id is not None:
        appt = db.query_one("SELECT patient_id FROM appointments WHERE appointment_id=%s", (appt_id,))
        if not appt:
            errors.append("Selected appointment does not exist.")
        elif patient_id is not None and appt["patient_id"] != patient_id:
            errors.append("The selected appointment belongs to a different patient.")
    consult = parse_money(f.get("consultation_fee"), "Consultation fee", errors)
    medicine = parse_money(f.get("medicine_charges"), "Medicine charges", errors)
    room = parse_money(f.get("room_charges"), "Room charges", errors)
    other = parse_money(f.get("other_charges"), "Other charges", errors)
    status = (f.get("payment_status") or "").strip()
    method = (f.get("payment_method") or "").strip()
    if status not in PAY_STATUS:
        errors.append("Select a payment status.")
    if status == "Paid" and method not in PAY_METHODS:
        errors.append("Select a payment method for a paid bill.")
    if status != "Paid":
        method = None
    b_date = parse_date(f.get("bill_date"))
    if b_date is None:
        errors.append("Select a valid bill date.")
    if consult + medicine + room + other <= 0:
        errors.append("Total bill amount must be greater than zero.")
    return (patient_id, appt_id, consult, medicine, room, other, status, method or None, b_date), errors


@app.route("/bills")
def bills():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    sql = "SELECT * FROM v_bill_details WHERE 1=1"
    params = []
    if q:
        sql += " AND (patient_name LIKE %s OR bill_id = %s)"
        params += [f"%{q}%", id_from_search(q)]
    if status in PAY_STATUS:
        sql += " AND payment_status = %s"
        params.append(status)
    sql += " ORDER BY bill_id DESC"
    totals = db.query_one(
        "SELECT COUNT(*) AS bills, COALESCE(SUM(total_amount),0) AS billed, "
        "COALESCE(SUM(CASE WHEN payment_status='Paid' THEN total_amount END),0) AS paid, "
        "COALESCE(SUM(CASE WHEN payment_status='Pending' THEN total_amount END),0) AS pending FROM bills")
    return render_template("bills.html", bills=db.query_all(sql, params), totals=totals, q=q, status=status)


@app.route("/bills/add", methods=["GET", "POST"])
def add_bill():
    patients_, appts = bill_form_data()
    if request.method == "POST":
        clean, errors = clean_bill(request.form)
        if not errors:
            try:
                new_id, _ = db.execute(
                    "INSERT INTO bills (patient_id, appointment_id, consultation_fee, medicine_charges, "
                    "room_charges, other_charges, payment_status, payment_method, bill_date) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", clean)
                flash(f"Bill {bid(new_id)} generated successfully.", "success")
                return redirect(url_for("view_bill", id=new_id))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("bill_form.html", item=request.form, edit=False, patients=patients_, appts=appts)
    prefill = {"bill_date": date.today().isoformat(), "payment_status": "Pending"}
    pre_appt = parse_int(request.args.get("appointment_id"))
    if pre_appt:
        a = db.query_one("SELECT patient_id, consultation_fee FROM v_appointment_details "
                         "WHERE appointment_id = %s", (pre_appt,))
        if a:
            prefill.update(appointment_id=str(pre_appt), patient_id=str(a["patient_id"]),
                           consultation_fee=str(a["consultation_fee"]))
    return render_template("bill_form.html", item=prefill, edit=False, patients=patients_, appts=appts)


@app.route("/bills/<int:id>")
def view_bill(id):
    bill = db.query_one("SELECT * FROM v_bill_details WHERE bill_id = %s", (id,))
    if not bill:
        flash("Bill not found.", "danger")
        return redirect(url_for("bills"))
    return render_template("bill_view.html", bill=bill)


@app.route("/bills/<int:id>/edit", methods=["GET", "POST"])
def edit_bill(id):
    bill = db.query_one("SELECT * FROM bills WHERE bill_id = %s", (id,))
    if not bill:
        flash("Bill not found.", "danger")
        return redirect(url_for("bills"))
    patients_, appts = bill_form_data()
    if request.method == "POST":
        clean, errors = clean_bill(request.form)
        if not errors:
            try:
                db.execute(
                    "UPDATE bills SET patient_id=%s, appointment_id=%s, consultation_fee=%s, medicine_charges=%s, "
                    "room_charges=%s, other_charges=%s, payment_status=%s, payment_method=%s, bill_date=%s "
                    "WHERE bill_id=%s", clean + (id,))
                flash("Bill updated successfully.", "success")
                return redirect(url_for("view_bill", id=id))
            except pymysql.Error as err:
                errors.append(db_error_message(err))
        show_errors(errors)
        return render_template("bill_form.html", item=request.form, edit=True, bill_id_=id,
                               patients=patients_, appts=appts)
    return render_template("bill_form.html", item=bill, edit=True, bill_id_=id, patients=patients_, appts=appts)


@app.route("/bills/<int:id>/pay", methods=["POST"])
def pay_bill(id):
    method = request.form.get("payment_method", "")
    if method not in PAY_METHODS:
        flash("Select a payment method.", "danger")
    else:
        _, n = db.execute("UPDATE bills SET payment_status='Paid', payment_method=%s "
                          "WHERE bill_id=%s AND payment_status='Pending'", (method, id))
        flash("Payment recorded. Bill marked as Paid." if n else "Bill not found or already paid.",
              "success" if n else "info")
    return redirect(request.referrer or url_for("bills"))


@app.route("/bills/<int:id>/delete", methods=["POST"])
def delete_bill(id):
    _, n = db.execute("DELETE FROM bills WHERE bill_id = %s", (id,))
    flash("Bill deleted." if n else "Bill not found.", "success" if n else "danger")
    return redirect(url_for("bills"))


# ------------------------------------------------------------------
# DBMS concepts / reports (live SQL output)
# ------------------------------------------------------------------
REPORT_QUERIES = [
    ("SELECT + WHERE + ORDER BY", "Upcoming scheduled appointments, earliest first",
     """SELECT appointment_id, patient_name, doctor_name, appointment_date,
       TIME_FORMAT(appointment_time, '%h:%i %p') AS appointment_time
FROM v_appointment_details
WHERE status = 'Scheduled' AND appointment_date >= CURDATE()
ORDER BY appointment_date, appointment_time"""),
    ("INNER JOIN (3 tables)", "Appointments with patient and doctor names",
     """SELECT a.appointment_id, p.name AS patient, d.name AS doctor,
       d.specialization, a.appointment_date, a.status
FROM appointments a
INNER JOIN patients p ON a.patient_id = p.patient_id
INNER JOIN doctors d  ON a.doctor_id  = d.doctor_id
ORDER BY a.appointment_id"""),
    ("LEFT JOIN + GROUP BY + COUNT", "Appointments per patient (patients with zero visits are included)",
     """SELECT p.patient_id, p.name, COUNT(a.appointment_id) AS total_appointments
FROM patients p
LEFT JOIN appointments a ON p.patient_id = a.patient_id
GROUP BY p.patient_id, p.name
ORDER BY total_appointments DESC, p.name"""),
    ("LEFT JOIN + COUNT + AVG", "Doctors and average consultation fee per department",
     """SELECT dep.dept_name, COUNT(d.doctor_id) AS doctors,
       ROUND(AVG(d.consultation_fee), 2) AS avg_fee
FROM departments dep
LEFT JOIN doctors d ON dep.dept_id = d.dept_id
GROUP BY dep.dept_id, dep.dept_name
ORDER BY doctors DESC, dep.dept_name"""),
    ("Aggregate functions: COUNT, SUM, AVG", "Billing summary by payment status",
     """SELECT payment_status, COUNT(*) AS bills,
       SUM(total_amount) AS total_amount,
       ROUND(AVG(total_amount), 2) AS average_bill
FROM bills
GROUP BY payment_status"""),
    ("GROUP BY + HAVING", "Doctors who have two or more appointments",
     """SELECT d.name AS doctor, COUNT(a.appointment_id) AS appointments
FROM doctors d
INNER JOIN appointments a ON d.doctor_id = a.doctor_id
GROUP BY d.doctor_id, d.name
HAVING COUNT(a.appointment_id) >= 2
ORDER BY appointments DESC"""),
    ("Nested query (scalar subquery)", "Bills higher than the average bill amount",
     """SELECT b.bill_id, p.name AS patient, b.total_amount
FROM bills b
INNER JOIN patients p ON b.patient_id = p.patient_id
WHERE b.total_amount > (SELECT AVG(total_amount) FROM bills)
ORDER BY b.total_amount DESC"""),
    ("Subquery with NOT IN", "Doctors who have no appointments yet",
     """SELECT name, specialization
FROM doctors
WHERE doctor_id NOT IN (SELECT DISTINCT doctor_id FROM appointments)"""),
    ("Subquery with IN", "Patients who currently have a pending bill",
     """SELECT patient_id, name, phone
FROM patients
WHERE patient_id IN (SELECT patient_id FROM bills WHERE payment_status = 'Pending')"""),
    ("VIEW: v_department_summary", "Department summary through a view",
     "SELECT * FROM v_department_summary ORDER BY doctor_count DESC"),
    ("VIEW: v_appointment_details", "Appointment details through a view (latest 5)",
     """SELECT appointment_id, patient_name, doctor_name, dept_name, appointment_date, status
FROM v_appointment_details
ORDER BY appointment_id DESC
LIMIT 5"""),
]


@app.route("/reports")
def reports():
    results = []
    for concept, title, sql in REPORT_QUERIES:
        cur = db.get_db().cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
        results.append({"concept": concept, "title": title, "sql": sql,
                        "cols": cols, "rows": rows})
        cur.close()
    return render_template("reports.html", results=results)


def start_app():
    err = db.check_connection()
    if err:
        print("\n[ERROR] Cannot connect to MariaDB / database 'hospital_management':")
        print("        ", err)
        print("\n  1. Make sure MariaDB Server is running.")
        print("  2. Check DB_HOST / DB_PORT / DB_USER / DB_PASSWORD in database.py.")
        print("  3. Create the database:  python database.py --init\n")
        sys.exit(1)
    db.ensure_admin()
    db.ensure_settings()
    app.run(debug=True)


# ------------------------------------------------------------------
if __name__ == "__main__":
    start_app()
