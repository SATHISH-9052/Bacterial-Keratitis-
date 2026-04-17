import os
import sqlite3
from flask import Blueprint, render_template
from db.database import execute_query
from auth.rbac import require_permission

analytics_bp = Blueprint('analytics', __name__)

def get_analytics_data():
    """Get ML prediction vs feedback comparison + risk distribution from bot DB"""
    bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
    data = {
        'bot_users': 0,
        'bot_screens': 0,
        'risk_dist': {'high': 0, 'med': 0, 'low': 0},
        'predictions': {'keratitis': 0, 'normal': 0, 'other': 0},
        'feedback': {'correct': 0, 'incorrect': 0, 'no_feedback': 0},
        'total_feedback': 0
    }
    
    if not os.path.exists(bot_db_path):
        return data
    
    try:
        conn = sqlite3.connect(bot_db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        data['bot_users'] = cur.execute("SELECT COUNT(*) as c FROM users").fetchone()['c']
        data['bot_screens'] = cur.execute("SELECT COUNT(*) as c FROM history").fetchone()['c']
        
        # Risk distribution
        data['risk_dist']['high'] = cur.execute("SELECT COUNT(*) as c FROM history WHERE risk='High'").fetchone()['c']
        data['risk_dist']['med'] = cur.execute("SELECT COUNT(*) as c FROM history WHERE risk='Medium'").fetchone()['c']
        data['risk_dist']['low'] = cur.execute("SELECT COUNT(*) as c FROM history WHERE risk='Low'").fetchone()['c']
        
        # Prediction breakdown
        data['predictions']['keratitis'] = cur.execute("SELECT COUNT(*) as c FROM history WHERE condition='keratitis'").fetchone()['c']
        data['predictions']['normal'] = cur.execute("SELECT COUNT(*) as c FROM history WHERE condition='normal'").fetchone()['c']
        data['predictions']['other'] = cur.execute("SELECT COUNT(*) as c FROM history WHERE condition NOT IN ('keratitis', 'normal')").fetchone()['c']
        
        # Feedback analysis
        data['feedback']['correct'] = cur.execute("SELECT COUNT(*) as c FROM feedback WHERE user_feedback='correct'").fetchone()['c']
        data['feedback']['incorrect'] = cur.execute("SELECT COUNT(*) as c FROM feedback WHERE user_feedback='incorrect'").fetchone()['c']
        data['total_feedback'] = data['feedback']['correct'] + data['feedback']['incorrect']
        data['feedback']['no_feedback'] = data['bot_screens'] - data['total_feedback']
        
        conn.close()
    except Exception as e:
        print(f"Analytics error: {e}")
    
    return data


@analytics_bp.route('/')
@require_permission('view_analytics')
def dashboard():
    # Hospital DB stats
    hospital_patients = execute_query("SELECT COUNT(*) as c FROM patients", fetchone=True)['c']
    hospital_consults = execute_query("SELECT COUNT(*) as c FROM consultations", fetchone=True)['c']
    
    # Bot + ML analytics
    analytics = get_analytics_data()
    
    stats = {
        'hospital_patients': hospital_patients,
        'hospital_consults': hospital_consults,
        **analytics
    }
    
    return render_template('analytics/dashboard.html', stats=stats)
