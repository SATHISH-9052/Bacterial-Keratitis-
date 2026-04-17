from flask import Blueprint, request, session, redirect, url_for, flash
from db.database import execute_query
from auth.rbac import require_permission

whatsapp_bp = Blueprint('whatsapp', __name__)

@whatsapp_bp.route('/log', methods=['POST'])
@require_permission('send_whatsapp_referral')
def log_referral():
    # This acts as an auditing wrapper before redirecting to the actual wa.me link
    patient_id = request.form.get('patient_id')
    whatsapp_number = request.form.get('whatsapp_number')
    message = request.form.get('message')
    
    execute_query("""
        INSERT INTO whatsapp_referrals (patient_id, sent_by, whatsapp_number, message)
        VALUES (?, ?, ?, ?)
    """, (patient_id, session['user_id'], whatsapp_number, message), commit=True)
    
    # We do the actual redirect using JS on the client side, but we flash a success here
    flash("WhatsApp referral logged in audit trail.", "success")
    # Redirect back to referring page, typically patient detail
    return redirect(url_for('patient.detail', id=patient_id))
