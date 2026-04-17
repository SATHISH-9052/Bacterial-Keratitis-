from db.database import get_connection
from auth.rbac import has_access

def add_patient(staff_role, name, age, gender, phone):
    if not has_access(staff_role, "receptionist"):
        return "❌ Access denied: Cannot add patient"

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO patients (name, age, gender, phone) VALUES (?, ?, ?, ?)",
        (name, age, gender, phone)
    )

    conn.commit()
    conn.close()
    return "✅ Patient registered successfully"


def view_patients(staff_role):
    if not has_access(staff_role, "nurse"):
        return "❌ Access denied: Cannot view patients"

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT patient_id, name, age, gender FROM patients")
    data = cur.fetchall()

    conn.close()
    return data
    
from auth.rbac import has_access
from auth.permissions import PERMISSIONS
from db.db import get_staff_role, log_access

def view_basic_patient(staff_id, patient_id):
    role = get_staff_role(staff_id)
    if not has_access(role, PERMISSIONS["view_basic_patient"]):
        raise PermissionError("Access denied")

    log_access(staff_id, patient_id, "view_basic_patient")
    return "basic patient data"
