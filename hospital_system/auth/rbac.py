from flask import session, redirect, url_for, flash
from functools import wraps

# Minimum level required per resource
PERMISSIONS = {
    "view_dashboard": 1,
    "view_patients_list": 2,
    "add_patient": 2,
    "view_lab_results": 3,
    "add_lab_results": 3,
    "view_medical_records": 4,
    "add_medical_records": 4,
    "view_ml_reports": 5,
    "send_whatsapp_referral": 5,
    "create_staff_except_admin": 6,
    "view_analytics": 6,
    "create_any_staff": 7,
    "view_audit_log": 7
}

def require_permission(resource_key):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
                
            user_level = session.get('role_level', 0)
            required_level = PERMISSIONS.get(resource_key, 99)
            
            if user_level < required_level:
                flash("You don't have permission to access this resource.", "danger")
                return redirect(url_for('dashboard.index'))
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
