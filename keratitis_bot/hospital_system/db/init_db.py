import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), 'hospital.db')

def init_db():
    print(f"Initializing database at {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. ROLES TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS roles (
        role_id INTEGER PRIMARY KEY AUTOINCREMENT,
        role_name TEXT UNIQUE NOT NULL,
        level INTEGER NOT NULL
    )
    """)

    # 2. STAFF TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS staff (
        staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role_id INTEGER,
        created_by INTEGER,
        email TEXT,
        phone TEXT,
        is_active BOOLEAN DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (role_id) REFERENCES roles(role_id),
        FOREIGN KEY (created_by) REFERENCES staff(staff_id)
    )
    """)

    # 3. PATIENTS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        gender TEXT,
        phone TEXT,
        whatsapp_number TEXT,
        address TEXT,
        blood_group TEXT,
        emergency_contact TEXT,
        registered_by INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        health_id TEXT,
        FOREIGN KEY (registered_by) REFERENCES staff(staff_id)
    )
    """)

    # 4. CONSULTATIONS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS consultations (
        consultation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        doctor_id INTEGER,
        symptoms TEXT,
        diagnosis TEXT,
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY (doctor_id) REFERENCES staff(staff_id)
    )
    """)

    # 5. MEDICAL RECORDS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS medical_records (
        record_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        added_by INTEGER,
        record_type TEXT,
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY (added_by) REFERENCES staff(staff_id)
    )
    """)

    # 6. LAB RESULTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS lab_results (
        result_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        added_by INTEGER,
        test_name TEXT,
        result TEXT,
        remarks TEXT,
        status TEXT DEFAULT 'Pending',
        risk_level TEXT DEFAULT 'Low',
        attachment_path TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY (added_by) REFERENCES staff(staff_id)
    )
    """)

    # 7. ML REPORTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ml_reports (
        report_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        health_id TEXT,
        prediction TEXT,
        confidence REAL,
        risk_level TEXT,
        gradcam_path TEXT,
        source TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
    )
    """)

    # 8. WHATSAPP REFERRALS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS whatsapp_referrals (
        referral_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        sent_by INTEGER,
        whatsapp_number TEXT,
        message TEXT,
        sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY (sent_by) REFERENCES staff(staff_id)
    )
    """)

    # 9. AUDIT LOG
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_log (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        staff_id INTEGER,
        action TEXT NOT NULL,
        target_table TEXT,
        target_id INTEGER,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (staff_id) REFERENCES staff(staff_id)
    )
    """)

    # 10. ANNOUNCEMENTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS announcements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        created_by INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (created_by) REFERENCES staff(staff_id)
    )
    """)

    # SEED ROLES
    roles = [
        ("General Employee", 1),
        ("Receptionist", 2),
        ("Lab Assistant", 3),
        ("Nurse", 4),
        ("Doctor", 5),
        ("Management", 6),
        ("Admin", 7)
    ]
    
    for role_name, level in roles:
        cursor.execute(
            "INSERT OR IGNORE INTO roles (role_name, level) VALUES (?, ?)",
            (role_name, level)
        )

    # SEED DEFAULT ADMIN
    cursor.execute("SELECT role_id FROM roles WHERE role_name = 'Admin'")
    admin_role_id = cursor.fetchone()[0]

    cursor.execute("SELECT staff_id FROM staff WHERE username = 'admin'")
    if not cursor.fetchone():
        hashed_pw = generate_password_hash("Admin@1234")
        cursor.execute("""
            INSERT INTO staff (full_name, username, password_hash, role_id, is_active)
            VALUES (?, ?, ?, ?, 1)
        """, ("System Admin", "admin", hashed_pw, admin_role_id))
        print("✅ Default admin created. (admin / Admin@1234)")

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully.")

if __name__ == "__main__":
    init_db()
