from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from db.database import execute_query
from auth.rbac import require_permission

lab_bp = Blueprint('lab', __name__)

@lab_bp.route('/')
@require_permission('view_lab_results')
def list_labs():
    labs = execute_query("""
        SELECT l.*, p.name as patient_name, s.full_name as added_by_name
        FROM lab_results l
        JOIN patients p ON l.patient_id = p.patient_id
        LEFT JOIN staff s ON l.added_by = s.staff_id
        ORDER BY l.created_at DESC
    """, fetchall=True)
    
    # Stats for Lab Assitant Dashboard widgets
    stats = {}
    stats['pending'] = execute_query("SELECT COUNT(*) as c FROM lab_results WHERE status='Pending'", fetchone=True)['c']
    stats['completed_today'] = execute_query("SELECT COUNT(*) as c FROM lab_results WHERE status='Completed' AND date(created_at) = date('now')", fetchone=True)['c']
    stats['high_risk'] = execute_query("SELECT COUNT(*) as c FROM lab_results WHERE risk_level='High' AND status='Pending'", fetchone=True)['c']
    
    # Fetch patients for the "Add new result" dropdown
    patients = execute_query("SELECT patient_id, name FROM patients ORDER BY name", fetchall=True)
    
    return render_template('lab/list.html', labs=labs, stats=stats, patients=patients)

@lab_bp.route('/add', methods=['POST'])
@require_permission('add_lab_results')
def add():
    patient_id = request.form.get('patient_id')
    test_type = request.form.get('test_type')
    result = request.form.get('result')
    risk_level = request.form.get('risk_level')
    status = request.form.get('status')
    
    execute_query("""
        INSERT INTO lab_results (patient_id, added_by, test_name, result, risk_level, status)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (patient_id, session['user_id'], test_type, result, risk_level, status), commit=True)
    
    new_id = execute_query("SELECT last_insert_rowid() as id", fetchone=True)['id']
    execute_query(
        "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
        (session['user_id'], 'add_lab_result', 'lab_results', new_id), commit=True
    )
    
    flash("Diagnostic report submitted successfully.", "success")
    return redirect(url_for('lab.list_labs'))
