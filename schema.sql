-- =====================================================================
--  HOSPITAL MANAGEMENT SYSTEM  -  MySQL schema + sample data
--  WARNING: running this file DROPS and re-creates the database,
--           so all existing data is replaced by the sample data below.
--  Run in MySQL Workbench:  File > Open SQL Script > select this file
--                           > click the lightning bolt (Execute).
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
--  SAMPLE DATA (for demonstration)
--  The admin account is created by the app/setup script (hashed password).
-- =====================================================================

INSERT INTO departments (dept_name, location, description) VALUES
('Cardiology',        'Block A, Floor 2', 'Heart and blood vessel care'),
('Neurology',         'Block A, Floor 3', 'Brain and nervous system'),
('Orthopedics',       'Block B, Floor 1', 'Bones, joints and muscles'),
('Pediatrics',        'Block C, Floor 1', 'Child healthcare'),
('General Medicine',  'Block B, Ground',  'General health and fever clinic'),
('Dermatology',       'Block C, Floor 2', 'Skin, hair and nails');

INSERT INTO doctors (name, specialization, phone, email, availability, consultation_fee, dept_id) VALUES
('Dr. Ananya Rao',    'Cardiologist',       '9845012301', 'ananya.rao@hospital.com',    'Available',      800.00, 1),
('Dr. Vikram Shetty', 'Neurologist',        '9845012302', 'vikram.shetty@hospital.com', 'Available',      900.00, 2),
('Dr. Meera Kulkarni','Orthopedic Surgeon', '9845012303', 'meera.kulkarni@hospital.com','Available',      700.00, 3),
('Dr. Rohan Patil',   'Pediatrician',       '9845012304', 'rohan.patil@hospital.com',   'Available',      500.00, 4),
('Dr. Sneha Joshi',   'General Physician',  '9845012305', 'sneha.joshi@hospital.com',   'Available',      300.00, 5),
('Dr. Imran Khan',    'Dermatologist',      '9845012306', 'imran.khan@hospital.com',    'On Leave',       600.00, 6),
('Dr. Kavita Desai',  'Cardiologist',       '9845012307', 'kavita.desai@hospital.com',  'Not Available',  850.00, 1),
('Dr. Arjun Naik',    'General Physician',  '9845012308', 'arjun.naik@hospital.com',    'Available',      350.00, 5);

INSERT INTO patients (name, age, gender, phone, address, blood_group) VALUES
('Rahul Sharma',    34, 'Male',   '9900110011', '12 MG Road, Bagalkote',          'B+'),
('Priya Nair',      28, 'Female', '9900110012', '45 Gandhi Nagar, Belagavi',      'O+'),
('Mohammed Ali',    52, 'Male',   '9900110013', '7 Station Road, Hubballi',       'A+'),
('Sunita Patil',    61, 'Female', '9900110014', '23 Nehru Colony, Vijayapura',    'AB+'),
('Aarav Kumar',      6, 'Male',   '9900110015', '88 Lake View, Dharwad',          'O-'),
('Deepa Hegde',     39, 'Female', '9900110016', '5 Temple Street, Bagalkote',     'A-'),
('Suresh Gowda',    47, 'Male',   '9900110017', '19 Market Road, Belagavi',       'B-'),
('Fatima Sheikh',   23, 'Female', '9900110018', '31 Cantonment, Hubballi',        'O+'),
('Kiran Bhat',      71, 'Male',   '9900110019', '2 Hill Side, Dharwad',           'AB-'),
('Lakshmi Reddy',   44, 'Female', '9900110020', '66 Ring Road, Bagalkote',        'A+'),
('Anil Deshpande',  58, 'Male',   '9900110021', '14 Park Avenue, Belagavi',       'B+'),
('Zoya Khan',       12, 'Female', '9900110022', '9 Rose Garden, Vijayapura',      'O+');

-- Dates are relative to today so the demo always looks current
INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, reason, status) VALUES
(1,  1, DATE_SUB(CURDATE(), INTERVAL 6 DAY), '10:00:00', 'Chest pain and breathlessness', 'Completed'),
(2,  5, DATE_SUB(CURDATE(), INTERVAL 5 DAY), '11:30:00', 'Fever and cold',                'Completed'),
(3,  3, DATE_SUB(CURDATE(), INTERVAL 4 DAY), '09:30:00', 'Knee pain',                     'Completed'),
(4,  2, DATE_SUB(CURDATE(), INTERVAL 3 DAY), '14:00:00', 'Frequent headaches',            'Completed'),
(5,  4, DATE_SUB(CURDATE(), INTERVAL 2 DAY), '10:30:00', 'Routine vaccination',           'Completed'),
(6,  5, DATE_SUB(CURDATE(), INTERVAL 2 DAY), '15:00:00', 'Stomach ache',                  'Cancelled'),
(7,  1, DATE_SUB(CURDATE(), INTERVAL 1 DAY), '16:00:00', 'Blood pressure check',          'Completed'),
(8,  8, CURDATE(),                           '10:00:00', 'Seasonal allergy',              'Scheduled'),
(9,  2, CURDATE(),                           '11:00:00', 'Dizziness and numbness',        'Scheduled'),
(10, 3, DATE_ADD(CURDATE(), INTERVAL 1 DAY), '09:30:00', 'Back pain',                     'Scheduled'),
(1,  5, DATE_ADD(CURDATE(), INTERVAL 1 DAY), '12:00:00', 'Follow-up consultation',        'Scheduled'),
(12, 4, DATE_ADD(CURDATE(), INTERVAL 2 DAY), '10:00:00', 'Persistent cough',              'Scheduled'),
(4,  1, DATE_ADD(CURDATE(), INTERVAL 3 DAY), '15:30:00', 'ECG review',                    'Scheduled'),
(3,  8, DATE_ADD(CURDATE(), INTERVAL 4 DAY), '11:30:00', 'Diabetes check-up',             'Scheduled');

INSERT INTO bills (patient_id, appointment_id, consultation_fee, medicine_charges, room_charges, other_charges, payment_status, payment_method, bill_date) VALUES
(1, 1,  800.00, 1250.00,    0.00,  600.00, 'Paid',    'UPI',       DATE_SUB(CURDATE(), INTERVAL 6 DAY)),
(2, 2,  300.00,  420.00,    0.00,    0.00, 'Paid',    'Cash',      DATE_SUB(CURDATE(), INTERVAL 5 DAY)),
(3, 3,  700.00,  900.00, 2500.00, 1500.00, 'Pending', NULL,        DATE_SUB(CURDATE(), INTERVAL 4 DAY)),
(4, 4,  900.00,  650.00,    0.00, 3200.00, 'Paid',    'Insurance', DATE_SUB(CURDATE(), INTERVAL 3 DAY)),
(5, 5,  500.00,  150.00,    0.00,  250.00, 'Paid',    'Card',      DATE_SUB(CURDATE(), INTERVAL 2 DAY)),
(7, 7,  800.00,  540.00,    0.00,  400.00, 'Pending', NULL,        DATE_SUB(CURDATE(), INTERVAL 1 DAY));
