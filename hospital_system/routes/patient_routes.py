import os
import string
import random
import sqlite3
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from db.database import execute_query
from auth.rbac import require_permission

patient_bp = Blueprint('patient', __name__)

# -----------------------------------
# Health ID Generator
# -----------------------------------
def generate_health_id():
    """Generate a unique Health ID in format HID-XXXX-XXXX"""
    chars = string.ascii_uppercase + string.digits
    while True:
        part1 = ''.join(random.choices(chars, k=4))
        part2 = ''.join(random.choices(chars, k=4))
        hid = f"HID-{part1}-{part2}"
        existing = execute_query("SELECT patient_id FROM patients WHERE health_id = ?", (hid,), fetchone=True)
        if not existing:
            return hid

def pre_register_in_bot_db(health_id, name, age, blood_group):
    """Write a pre-registration entry into the Telegram bot's history.db"""
    bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
    if not os.path.exists(bot_db_path):
        return False
    try:
        conn = sqlite3.connect(bot_db_path)
        cursor = conn.cursor()
        # Check if health_id already exists
        cursor.execute("SELECT health_id FROM users WHERE health_id=?", (health_id,))
        if not cursor.fetchone():
            from datetime import datetime
            cursor.execute(
                "INSERT INTO users (health_id, telegram_id, name, age, blood_group, medical_notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (health_id, None, name, age, blood_group, "Pre-registered by hospital", datetime.now().strftime("%Y-%m-%d %H:%M"))
            )
            conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error pre-registering in bot DB: {e}")
        return False


# -----------------------------------
# LIST PATIENTS
# -----------------------------------
@patient_bp.route('/')
@require_permission('view_patients_list')
def list_patients():
    patients = execute_query("""
        SELECT p.*, s.full_name as registered_by_name
        FROM patients p
        LEFT JOIN staff s ON p.registered_by = s.staff_id
        ORDER BY p.created_at DESC
    """, fetchall=True)
    
    return render_template('patients/list.html', patients=patients)


# -----------------------------------
# ADD PATIENT (with auto Health ID + bot pre-registration)
# -----------------------------------
@patient_bp.route('/add', methods=['GET', 'POST'])
@require_permission('add_patient')
def add():
    if request.method == 'POST':
        name = request.form.get('name')
        age = request.form.get('age')
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        whatsapp = request.form.get('whatsapp_number')
        email = request.form.get('email')
        health_id = request.form.get('health_id', '').strip()
        emergency_contact = request.form.get('emergency_contact')
        blood_group = request.form.get('blood_group')
        
        # Auto-generate Health ID if not provided
        if not health_id:
            health_id = generate_health_id()
        
        execute_query("""
            INSERT INTO patients (name, age, gender, phone, whatsapp_number, blood_group, emergency_contact, registered_by, health_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, age, gender, phone, whatsapp, blood_group, emergency_contact, session.get('user_id'), health_id), commit=True)
        
        new_id = execute_query("SELECT last_insert_rowid() as id", fetchone=True)['id']
        execute_query(
            "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
            (session['user_id'], 'register_patient', 'patients', new_id), commit=True
        )
        
        # Pre-register in Telegram bot's DB
        pre_register_in_bot_db(health_id, name, age, blood_group)
        
        flash(f"Patient {name} registered. Health ID: {health_id}", "success")
        return redirect(url_for('patient.list_patients'))
        
    return render_template('patients/add.html')


# -----------------------------------
# PATIENT DETAIL
# -----------------------------------
@patient_bp.route('/<int:id>')
@require_permission('view_patients_list')
def detail(id):
    patient = execute_query("SELECT * FROM patients WHERE patient_id = ?", (id,), fetchone=True)
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for('patient.list_patients'))
        
    medical_records = execute_query("SELECT m.*, s.full_name FROM medical_records m JOIN staff s ON m.added_by = s.staff_id WHERE m.patient_id = ? ORDER BY m.created_at DESC", (id,), fetchall=True)
    consultations = execute_query("SELECT c.*, s.full_name as doctor_name FROM consultations c JOIN staff s ON c.doctor_id = s.staff_id WHERE c.patient_id = ? ORDER BY c.created_at DESC", (id,), fetchall=True)
    lab_results = execute_query("SELECT l.*, s.full_name FROM lab_results l JOIN staff s ON l.added_by = s.staff_id WHERE l.patient_id = ? ORDER BY l.created_at DESC", (id,), fetchall=True)
    
    # Retrieve AI data
    ml_reports = execute_query("SELECT * FROM ml_reports WHERE patient_id = ? ORDER BY created_at DESC", (id,), fetchall=True)
    
    # Fetch linked telegram bot data
    bot_history = []
    if patient['health_id']:
        try:
            bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
            conn = sqlite3.connect(bot_db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT * FROM history WHERE health_id = ? ORDER BY timestamp DESC", (patient['health_id'],))
            bot_history = cur.fetchall()
            conn.close()
        except:
            pass

    # Find bot username info
    bot_username = "Eyehealthcarebot"
            
    execute_query("INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
                  (session['user_id'], 'view_patient', 'patients', id), commit=True)
                  
    return render_template('patients/detail.html', 
                          patient=patient, 
                          medical_records=medical_records, 
                          consultations=consultations,
                          lab_results=lab_results,
                          ml_reports=ml_reports,
                          bot_history=bot_history,
                          bot_username=bot_username)


# -----------------------------------
# EDIT PATIENT
# -----------------------------------
@patient_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@require_permission('add_patient')
def edit(id):
    patient = execute_query("SELECT * FROM patients WHERE patient_id = ?", (id,), fetchone=True)
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for('patient.list_patients'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        age = request.form.get('age')
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        whatsapp = request.form.get('whatsapp_number')
        emergency_contact = request.form.get('emergency_contact')
        blood_group = request.form.get('blood_group')
        
        execute_query("""
            UPDATE patients SET name=?, age=?, gender=?, phone=?, whatsapp_number=?, blood_group=?, emergency_contact=?
            WHERE patient_id=?
        """, (name, age, gender, phone, whatsapp, blood_group, emergency_contact, id), commit=True)
        
        execute_query(
            "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
            (session['user_id'], 'edit_patient', 'patients', id), commit=True
        )
        
        flash(f"Patient {name} updated successfully.", "success")
        return redirect(url_for('patient.detail', id=id))
    
    return render_template('patients/edit.html', patient=patient)


# -----------------------------------
# DELETE PATIENT (Admin/Management only)
# -----------------------------------
@patient_bp.route('/<int:id>/delete', methods=['POST'])
@require_permission('create_staff_except_admin')  # Level 6+ = Management/Admin
def delete(id):
    patient = execute_query("SELECT name, health_id FROM patients WHERE patient_id = ?", (id,), fetchone=True)
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for('patient.list_patients'))
    
    patient_name = patient['name']
    health_id = patient['health_id']
    
    # Delete related records
    execute_query("DELETE FROM medical_records WHERE patient_id = ?", (id,), commit=True)
    execute_query("DELETE FROM consultations WHERE patient_id = ?", (id,), commit=True)
    execute_query("DELETE FROM lab_results WHERE patient_id = ?", (id,), commit=True)
    execute_query("DELETE FROM ml_reports WHERE patient_id = ?", (id,), commit=True)
    execute_query("DELETE FROM patients WHERE patient_id = ?", (id,), commit=True)
    
    # Also remove from bot DB if linked
    if health_id:
        try:
            bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
            conn = sqlite3.connect(bot_db_path)
            conn.execute("DELETE FROM users WHERE health_id = ?", (health_id,))
            conn.execute("DELETE FROM history WHERE health_id = ?", (health_id,))
            conn.commit()
            conn.close()
        except:
            pass
    
    execute_query(
        "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
        (session['user_id'], 'delete_patient', 'patients', id), commit=True
    )
    
    flash(f"Patient {patient_name} has been permanently deleted.", "warning")
    return redirect(url_for('patient.list_patients'))
