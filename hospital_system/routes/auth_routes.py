import os
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.security import check_password_hash
from db.database import execute_query

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Admin bypass for setup (if needed)
        
        user = execute_query("""
            SELECT s.*, r.role_name, r.level 
            FROM staff s
            JOIN roles r ON s.role_id = r.role_id
            WHERE s.username = ? AND s.is_active = 1
        """, (username,), fetchone=True)
        
        if user and check_password_hash(user['password_hash'], password):
            # Login successful
            session['user_id'] = user['staff_id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role_id'] = user['role_id']
            session['role_name'] = user['role_name']
            session['role_level'] = user['level']
            
            # Log action
            execute_query(
                "INSERT INTO audit_log (staff_id, action, target_table) VALUES (?, ?, ?)",
                (user['staff_id'], 'login', 'staff'), commit=True
            )
            
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard.index'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
