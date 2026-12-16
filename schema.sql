-- =====================================================================
--  HOSPITAL MANAGEMENT SYSTEM  -  MariaDB schema (clean, no dummy data)
--  WARNING: running this file DROPS and re-creates the database,
--           removing all existing data.
--  Run via CLI:  python database.py --init
-- =====================================================================

DROP DATABASE IF EXISTS hospital_management;
CREATE DATABASE hospital_management
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE hospital_management;

-- ---------------------------------------------------------------------
-- 1. ADMIN  (login accounts; the password is stored as a hash)
-- ---------------------------------------------------------------------
CREATE TABLE admin (
    admin_id      INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. DEPARTMENTS
-- ---------------------------------------------------------------------
CREATE TABLE departments (
    dept_id     INT AUTO_INCREMENT PRIMARY KEY,
    dept_name   VARCHAR(100) NOT NULL UNIQUE,
    location    VARCHAR(100),
    description VARCHAR(255)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. DOCTORS   (each doctor belongs to at most one department)
--    Deleting a department keeps the doctor (dept_id becomes NULL).
-- ---------------------------------------------------------------------
CREATE TABLE doctors (
    doctor_id        INT AUTO_INCREMENT PRIMARY KEY,
    name             VARCHAR(100) NOT NULL,
    specialization   VARCHAR(100) NOT NULL,
    phone            CHAR(10)     NOT NULL,
    email            VARCHAR(100) UNIQUE,
    availability     ENUM('Available','Not Available','On Leave') NOT NULL DEFAULT 'Available',
    consultation_fee DECIMAL(10,2) NOT NULL DEFAULT 0.00 CHECK (consultation_fee >= 0),
    dept_id          INT NULL,
    CONSTRAINT fk_doctor_dept FOREIGN KEY (dept_id)
        REFERENCES departments(dept_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. PATIENTS
-- ---------------------------------------------------------------------
CREATE TABLE patients (
    patient_id  INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    age         TINYINT UNSIGNED NOT NULL CHECK (age <= 120),
    gender      ENUM('Male','Female','Other') NOT NULL,
    phone       CHAR(10)     NOT NULL,
    address     VARCHAR(255) NOT NULL,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. APPOINTMENTS   (links a patient with a doctor)
--    Deleting a patient or doctor also removes their appointments.
-- ---------------------------------------------------------------------
CREATE TABLE appointments (
    appointment_id   INT AUTO_INCREMENT PRIMARY KEY,
    patient_id       INT  NOT NULL,
    doctor_id        INT  NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason           VARCHAR(255),
    status           ENUM('Scheduled','Completed','Cancelled') NOT NULL DEFAULT 'Scheduled',
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_appt_patient FOREIGN KEY (patient_id)
        REFERENCES patients(patient_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_appt_doctor FOREIGN KEY (doctor_id)
        REFERENCES doctors(doctor_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. BILLS   (total_amount is a generated column: always consistent)
-- ---------------------------------------------------------------------
CREATE TABLE bills (
    bill_id           INT AUTO_INCREMENT PRIMARY KEY,
    patient_id        INT NOT NULL,
    appointment_id    INT NULL,
    consultation_fee  DECIMAL(10,2) NOT NULL DEFAULT 0.00 CHECK (consultation_fee >= 0),
    medicine_charges  DECIMAL(10,2) NOT NULL DEFAULT 0.00 CHECK (medicine_charges >= 0),
    room_charges      DECIMAL(10,2) NOT NULL DEFAULT 0.00 CHECK (room_charges >= 0),
    other_charges     DECIMAL(10,2) NOT NULL DEFAULT 0.00 CHECK (other_charges >= 0),
    total_amount      DECIMAL(12,2) GENERATED ALWAYS AS
                      (consultation_fee + medicine_charges + room_charges + other_charges) STORED,
    payment_status    ENUM('Paid','Pending') NOT NULL DEFAULT 'Pending',
    payment_method    ENUM('Cash','Card','UPI','Insurance') NULL,
    bill_date         DATE NOT NULL,
    CONSTRAINT fk_bill_patient FOREIGN KEY (patient_id)
        REFERENCES patients(patient_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_bill_appt FOREIGN KEY (appointment_id)
        REFERENCES appointments(appointment_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. SITE SETTINGS (dynamic CMS / Admin Panel configuration)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS site_settings (
    setting_key   VARCHAR(80)  PRIMARY KEY,
    setting_value TEXT         NOT NULL,
    updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. CMS ITEMS (dynamic public website sections/services/highlights)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cms_items (
    item_id      INT AUTO_INCREMENT PRIMARY KEY,
    section      VARCHAR(50)  NOT NULL DEFAULT 'service',
    title        VARCHAR(120) NOT NULL,
    subtitle     VARCHAR(120) NULL,
    description  TEXT         NOT NULL,
    icon         VARCHAR(60)  NOT NULL DEFAULT 'bi-heart-pulse-fill',
    image_path   VARCHAR(255) NULL,
    sort_order   INT          NOT NULL DEFAULT 0,
    is_active    TINYINT(1)   NOT NULL DEFAULT 1,
    created_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_appt_date    ON appointments(appointment_date);
CREATE INDEX idx_appt_doctor  ON appointments(doctor_id);
CREATE INDEX idx_appt_patient ON appointments(patient_id);
CREATE INDEX idx_bill_patient ON bills(patient_id);

-- =====================================================================
--  VIEWS
-- =====================================================================

-- Appointment + patient + doctor + department in one place
CREATE VIEW v_appointment_details AS
SELECT a.appointment_id, a.appointment_date, a.appointment_time, a.reason, a.status,
       p.patient_id, p.name AS patient_name, p.phone AS patient_phone,
       d.doctor_id, d.name AS doctor_name, d.specialization, d.consultation_fee,
       dep.dept_id, dep.dept_name
FROM appointments a
INNER JOIN patients p   ON a.patient_id = p.patient_id
INNER JOIN doctors d    ON a.doctor_id  = d.doctor_id
LEFT JOIN  departments dep ON d.dept_id = dep.dept_id;

-- Bill + patient (+ appointment date when linked)
CREATE VIEW v_bill_details AS
SELECT b.bill_id, b.patient_id, p.name AS patient_name, p.phone AS patient_phone,
       p.address AS patient_address,
       b.appointment_id, a.appointment_date,
       b.consultation_fee, b.medicine_charges, b.room_charges, b.other_charges,
       b.total_amount, b.payment_status, b.payment_method, b.bill_date
FROM bills b
INNER JOIN patients p ON b.patient_id = p.patient_id
LEFT JOIN  appointments a ON b.appointment_id = a.appointment_id;

-- Department summary: doctors per department
CREATE VIEW v_department_summary AS
SELECT dep.dept_id, dep.dept_name, dep.location, dep.description,
       COUNT(d.doctor_id) AS doctor_count
FROM departments dep
LEFT JOIN doctors d ON dep.dept_id = d.dept_id
GROUP BY dep.dept_id, dep.dept_name, dep.location, dep.description;

-- =====================================================================
--  Clean schema only (no dummy/sample data).
--  The default admin account is created automatically by ensure_admin().
-- =====================================================================
