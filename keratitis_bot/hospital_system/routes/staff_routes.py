import os
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash
from db.database import execute_query
from auth.rbac import require_permission

staff_bp = Blueprint('staff', __name__)

@staff_bp.route('/')
@require_permission('create_staff_except_admin')
def active_staff():
    staff_list = execute_query("""
        SELECT s.staff_id, s.full_name, s.username, s.email, s.is_active, s.created_at, r.role_name
        FROM staff s
        JOIN roles r ON s.role_id = r.role_id
        ORDER BY s.created_at DESC
    """, fetchall=True)
    return render_template('staff/list.html', staff=staff_list)

@staff_bp.route('/create', methods=['GET', 'POST'])
@require_permission('create_staff_except_admin')
def create():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        username = request.form.get('username')
        password = request.form.get('password')
        role_id = int(request.form.get('role_id'))
        email = request.form.get('email')
        phone = request.form.get('phone')
        
        # Check if username exists
        existing = execute_query("SELECT staff_id FROM staff WHERE username = ?", (username,), fetchone=True)
        if existing:
            flash("Username already exists.", "danger")
            return redirect(url_for('staff.create'))
            
        # Check permissions target
        target_role = execute_query("SELECT level FROM roles WHERE role_id = ?", (role_id,), fetchone=True)
        my_level = session.get('role_level', 0)
        if target_role and target_role['level'] >= my_level:
            flash("You cannot create a user with a role equal to or higher than your own.", "danger")
            return redirect(url_for('staff.create'))

        hashed_pw = generate_password_hash(password)
        
        execute_query("""
            INSERT INTO staff (full_name, username, password_hash, role_id, created_by, email, phone)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (full_name, username, hashed_pw, role_id, session['user_id'], email, phone), commit=True)
        
        # Log it
        new_staff_id = execute_query("SELECT last_insert_rowid() as id", fetchone=True)['id']
        execute_query(
            "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
            (session['user_id'], 'create_staff', 'staff', new_staff_id), commit=True
        )
        
        flash(f"Staff account for {full_name} created successfully.", "success")
        return redirect(url_for('staff.active_staff'))
        
    roles = execute_query("SELECT * FROM roles WHERE level < ? ORDER BY level DESC", (session.get('role_level', 0),), fetchall=True)
    return render_template('staff/create.html', roles=roles)


# -----------------------------------
# DELETE STAFF (Admin only)
# -----------------------------------
@staff_bp.route('/<int:id>/delete', methods=['POST'])
@require_permission('create_any_staff')  # Level 7 = Admin only
def delete(id):
    # Prevent self-deletion
    if id == session.get('user_id'):
        flash("You cannot delete your own account.", "danger")
        return redirect(url_for('staff.active_staff'))
    
    staff = execute_query("SELECT full_name, role_id FROM staff WHERE staff_id = ?", (id,), fetchone=True)
    if not staff:
        flash("Staff member not found.", "danger")
        return redirect(url_for('staff.active_staff'))
    
    # Verify target is lower level
    target_role = execute_query("SELECT level FROM roles WHERE role_id = ?", (staff['role_id'],), fetchone=True)
    if target_role and target_role['level'] >= session.get('role_level', 0):
        flash("You cannot delete a user with equal or higher privileges.", "danger")
        return redirect(url_for('staff.active_staff'))
    
    execute_query("DELETE FROM staff WHERE staff_id = ?", (id,), commit=True)
    execute_query(
        "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
        (session['user_id'], 'delete_staff', 'staff', id), commit=True
    )
    
    flash(f"Staff member {staff['full_name']} has been deleted.", "warning")
    return redirect(url_for('staff.active_staff'))


# -----------------------------------
# TOGGLE STAFF ACTIVE/INACTIVE
# -----------------------------------
@staff_bp.route('/<int:id>/toggle', methods=['POST'])
@require_permission('create_staff_except_admin')  # Level 6+ = Management/Admin
def toggle(id):
    if id == session.get('user_id'):
        flash("You cannot deactivate your own account.", "danger")
        return redirect(url_for('staff.active_staff'))
    
    staff = execute_query("SELECT is_active, full_name FROM staff WHERE staff_id = ?", (id,), fetchone=True)
    if not staff:
        flash("Staff member not found.", "danger")
        return redirect(url_for('staff.active_staff'))
    
    new_status = 0 if staff['is_active'] else 1
    execute_query("UPDATE staff SET is_active = ? WHERE staff_id = ?", (new_status, id), commit=True)
    
    status_text = "activated" if new_status else "deactivated"
    flash(f"Staff member {staff['full_name']} has been {status_text}.", "info")
    return redirect(url_for('staff.active_staff'))
