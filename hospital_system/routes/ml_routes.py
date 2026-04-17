import os
import sqlite3
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from db.database import execute_query
from auth.rbac import require_permission

ml_bp = Blueprint('ml', __name__)

def get_bot_screenings():
    """Fetch all screening results from the Telegram bot's history.db"""
    bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
    screenings = []
    
    if not os.path.exists(bot_db_path):
        return screenings
    
    try:
        conn = sqlite3.connect(bot_db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        # Join history with users to get patient name
        cur.execute("""
            SELECT h.health_id, h.timestamp, h.condition, h.confidence, h.risk,
                   u.name as patient_name, u.age, u.telegram_id
            FROM history h
            LEFT JOIN users u ON h.health_id = u.health_id
            ORDER BY h.timestamp DESC
        """)
        screenings = [dict(row) for row in cur.fetchall()]
        conn.close()
    except Exception as e:
        print(f"Error fetching bot screenings: {e}")
    
    return screenings


@ml_bp.route('/')
@require_permission('view_ml_reports')
def list_reports():
    # Get bot screening data (real AI results)
    bot_screenings = get_bot_screenings()
    
    # Get hospital-side ML reports (if any)
    try:
        hospital_reports = execute_query("""
            SELECT m.*, p.name as patient_name
            FROM ml_reports m
            JOIN patients p ON m.patient_id = p.patient_id
            ORDER BY m.created_at DESC
        """, fetchall=True) or []
    except:
        hospital_reports = []
    
    return render_template('ml_reports/list.html', 
                          bot_screenings=bot_screenings,
                          reports=hospital_reports)

@ml_bp.route('/<int:id>')
@require_permission('view_ml_reports')
def detail(id):
    report = execute_query("""
        SELECT m.*, p.name as patient_name, p.health_id
        FROM ml_reports m
        JOIN patients p ON m.patient_id = p.patient_id
        WHERE m.report_id = ?
    """, (id,), fetchone=True)
    
    if not report:
        flash("AI Report not found.", "danger")
        return redirect(url_for('ml.list_reports'))
        
    execute_query("INSERT INTO audit_log (staff_id, action, target_table, target_id) VALUES (?, ?, ?, ?)",
                  (session['user_id'], 'view_ml_report', 'ml_reports', id), commit=True)
    
    return render_template('ml_reports/detail.html', report=report)
