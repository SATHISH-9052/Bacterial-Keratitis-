from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db.database import execute_query
from auth.rbac import require_permission

settings_bp = Blueprint('settings', __name__)

@settings_bp.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user = execute_query("""
        SELECT s.*, r.role_name FROM staff s 
        JOIN roles r ON s.role_id = r.role_id
        WHERE s.staff_id = ?
    """, (session['user_id'],), fetchone=True)
    
    return render_template('settings/index.html', user=user)

@settings_bp.route('/change-password', methods=['POST'])
def change_password():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    current_pw = request.form.get('current_password')
    new_pw = request.form.get('new_password')
    confirm_pw = request.form.get('confirm_password')
    
    if not all([current_pw, new_pw, confirm_pw]):
        flash("All fields are required.", "danger")
        return redirect(url_for('settings.index'))
    
    if new_pw != confirm_pw:
        flash("New passwords do not match.", "danger")
        return redirect(url_for('settings.index'))
    
    if len(new_pw) < 6:
        flash("Password must be at least 6 characters.", "danger")
        return redirect(url_for('settings.index'))
    
    user = execute_query("SELECT password_hash FROM staff WHERE staff_id = ?", (session['user_id'],), fetchone=True)
    
    if not check_password_hash(user['password_hash'], current_pw):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for('settings.index'))
    
    new_hash = generate_password_hash(new_pw)
    execute_query("UPDATE staff SET password_hash = ? WHERE staff_id = ?", (new_hash, session['user_id']), commit=True)
    
    execute_query(
        "INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
        (session['user_id'], 'change_password', 'staff', session['user_id']), commit=True
    )
    
    flash("Password changed successfully!", "success")
    return redirect(url_for('settings.index'))
