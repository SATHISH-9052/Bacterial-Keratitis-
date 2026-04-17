from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from db.database import execute_query
from auth.rbac import require_permission

medical_bp = Blueprint('medical', __name__)

@medical_bp.route('/')
@require_permission('view_medical_records')
def list_records():
    records = execute_query("""
        SELECT m.*, p.name as patient_name, s.full_name as added_by_name
        FROM medical_records m
        JOIN patients p ON m.patient_id = p.patient_id
        JOIN staff s ON m.added_by = s.staff_id
        ORDER BY m.created_at DESC
    """, fetchall=True)
    return render_template('medical/list.html', records=records)

@medical_bp.route('/add/<int:patient_id>', methods=['GET', 'POST'])
@require_permission('add_medical_records')
def add(patient_id):
    patient = execute_query("SELECT patient_id, name FROM patients WHERE patient_id = ?", (patient_id,), fetchone=True)
    
    if request.method == 'POST':
        record_type = request.form.get('record_type')
        notes = request.form.get('notes')
        
        execute_query("""
            INSERT INTO medical_records (patient_id, added_by, record_type, notes)
            VALUES (?, ?, ?, ?)
        """, (patient_id, session['user_id'], record_type, notes), commit=True)
        
        new_id = execute_query("SELECT last_insert_rowid() as id", fetchone=True)['id']
        execute_query("INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
                      (session['user_id'], 'add_medical_record', 'medical_records', new_id), commit=True)
                      
        flash("Medical note added successfully.", "success")
        return redirect(url_for('patient.detail', id=patient_id))
        
    return render_template('medical/add.html', patient=patient)
