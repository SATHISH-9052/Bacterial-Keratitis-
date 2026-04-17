from auth.rbac import has_access
from db.database import get_connection
from datetime import datetime
from ml_bridge.keratitis_ml import run_keratitis_screening

def run_ai_screening(staff_role, doctor_id, patient_id, image_path):
    if not has_access(staff_role, "doctor"):
        return "❌ Access denied"

    result = run_keratitis_screening(image_path)

    if result["status"] != "success":
        return result

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO ml_reports
        (patient_id, doctor_id, prediction, confidence, risk_level, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        patient_id,
        doctor_id,
        result["prediction"],
        result["confidence"],
        result["risk"],
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()

    return result
