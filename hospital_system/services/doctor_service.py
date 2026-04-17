from db.db import save_doctor_notes, save_ml_report, get_patient_contact
from ml_bridge.call_ai import run_ai
from services.notification_service import send_whatsapp_notification
from auth.rbac import has_access
from auth.permissions import PERMISSIONS


def add_consultation_and_auto_screen(staff_id, patient_id, notes, image_path):
    """
    Doctor enters consultation → AI auto-runs → WhatsApp notification sent
    """

    # RBAC: only doctor can enter consultation
    if not has_access(get_staff_role(staff_id), PERMISSIONS["edit_medical_notes"]):
        raise PermissionError("Only doctors allowed")

    # 1. Save consultation
    save_doctor_notes(patient_id, staff_id, notes)

    # 2. Run AI automatically
    result = run_ai(image_path)

    # 3. Save ML report
    save_ml_report(
        patient_id=patient_id,
        doctor_id=staff_id,
        prediction=result["prediction"],
        confidence=result["confidence"],
        risk=result["risk"]
    )

    # 4. Notify patient via WhatsApp
    patient_phone = get_patient_contact(patient_id)
    send_whatsapp_notification(patient_phone, result)

    return "Consultation saved, AI screening completed, patient notified"
