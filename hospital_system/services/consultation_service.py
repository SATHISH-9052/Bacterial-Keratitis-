from db.database import get_connection
from auth.rbac import has_access
from datetime import datetime

def add_consultation(staff_role, doctor_id, patient_id, symptoms, notes):
    if not has_access(staff_role, "doctor"):
        return "❌ Access denied: Only doctors can add consultations"

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO consultations
        (patient_id, doctor_id, symptoms, notes, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        patient_id,
        doctor_id,
        symptoms,
        notes,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()
    return "✅ Consultation recorded successfully"


def view_consultations(staff_role, patient_id):
    if not has_access(staff_role, "nurse"):
        return "❌ Access denied"

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT consultation_id, symptoms, notes, created_at
        FROM consultations
        WHERE patient_id = ?
    """, (patient_id,))

    data = cur.fetchall()
    conn.close()
    return data
