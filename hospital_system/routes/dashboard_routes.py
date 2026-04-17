import os
import sqlite3
from flask import Blueprint, render_template, session
from db.database import execute_query
from auth.rbac import require_permission

dashboard_bp = Blueprint('dashboard', __name__)

def get_bot_stats():
    """Get real-time stats from the Telegram bot's history.db"""
    # From routes/ → hospital_system/ → project_root/ → keratitis_bot/
    bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
    stats = {
        'total_bot_users': 0,
        'live_linked_users': 0,
        'total_screenings': 0,
        'high_risk': 0,
        'medium_risk': 0,
        'low_risk': 0,
        'avg_accuracy': 'N/A',
        'correct_feedback': 0,
        'total_feedback': 0
    }
    
    if not os.path.exists(bot_db_path):
        return stats
    
    try:
        conn = sqlite3.connect(bot_db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        # Total registered bot users
        cur.execute("SELECT COUNT(*) as c FROM users")
        stats['total_bot_users'] = cur.fetchone()['c']
        
        # Users with active telegram_id (live linked)
        cur.execute("SELECT COUNT(*) as c FROM users WHERE telegram_id IS NOT NULL AND telegram_id != 0")
        stats['live_linked_users'] = cur.fetchone()['c']
        
        # Total screenings
        cur.execute("SELECT COUNT(*) as c FROM history")
        stats['total_screenings'] = cur.fetchone()['c']
        
        # Risk distribution
        cur.execute("SELECT COUNT(*) as c FROM history WHERE risk = 'High'")
        stats['high_risk'] = cur.fetchone()['c']
        
        cur.execute("SELECT COUNT(*) as c FROM history WHERE risk = 'Medium'")
        stats['medium_risk'] = cur.fetchone()['c']
        
        cur.execute("SELECT COUNT(*) as c FROM history WHERE risk = 'Low'")
        stats['low_risk'] = cur.fetchone()['c']
        
        # Feedback accuracy
        cur.execute("SELECT COUNT(*) as c FROM feedback")
        stats['total_feedback'] = cur.fetchone()['c']
        
        cur.execute("SELECT COUNT(*) as c FROM feedback WHERE user_feedback = 'correct'")
        stats['correct_feedback'] = cur.fetchone()['c']
        
        if stats['total_feedback'] > 0:
            accuracy = (stats['correct_feedback'] / stats['total_feedback']) * 100
            stats['avg_accuracy'] = f"{accuracy:.1f}%"
        
        conn.close()
    except Exception as e:
        print(f"Bot stats error: {e}")
    
    return stats


@dashboard_bp.route('/')
@require_permission('view_dashboard')
def index():
    role = session.get('role_name', '')
    role_level = session.get('role_level', 1)
    
    # Hospital DB stats
    total_patients = execute_query("SELECT COUNT(*) as c FROM patients", fetchone=True)['c']
    active_staff = execute_query("SELECT COUNT(*) as c FROM staff WHERE is_active = 1", fetchone=True)['c']
    pending_labs = execute_query("SELECT COUNT(*) as c FROM lab_results WHERE status = 'Pending'", fetchone=True)['c']
    
    # Recent patients (last 5)
    recent_patients = execute_query("""
        SELECT p.name, p.health_id, p.created_at 
        FROM patients p 
        ORDER BY p.created_at DESC LIMIT 5
    """, fetchall=True)
    
    # Bot stats (real-time from history.db)
    bot_stats = get_bot_stats()
    
    stats = {
        'total_patients': total_patients,
        'active_staff': active_staff,
        'pending_labs': pending_labs,
        'total_screenings': bot_stats['total_screenings'],
        'total_bot_users': bot_stats['total_bot_users'],
        'live_linked_users': bot_stats['live_linked_users'],
        'avg_accuracy': bot_stats['avg_accuracy'],
        'high_risk': bot_stats['high_risk'],
        'medium_risk': bot_stats['medium_risk'],
        'low_risk': bot_stats['low_risk'],
        'correct_feedback': bot_stats['correct_feedback'],
        'total_feedback': bot_stats['total_feedback'],
        'recent_patients': recent_patients
    }
    
    # Compute risk percentages for chart
    total_risk = stats['high_risk'] + stats['medium_risk'] + stats['low_risk']
    if total_risk > 0:
        stats['high_pct'] = round((stats['high_risk'] / total_risk) * 100, 1)
        stats['medium_pct'] = round((stats['medium_risk'] / total_risk) * 100, 1)
        stats['low_pct'] = round((stats['low_risk'] / total_risk) * 100, 1)
    else:
        stats['high_pct'] = 0
        stats['medium_pct'] = 0
        stats['low_pct'] = 0
    
    if role_level >= 6:
        return render_template('dashboard/admin.html', stats=stats)
    else:
        return render_template('dashboard/admin.html', stats=stats)
