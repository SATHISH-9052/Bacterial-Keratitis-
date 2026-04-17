import os
import sqlite3
from flask import Blueprint, render_template, session, redirect, url_for
from auth.rbac import require_permission

bot_users_bp = Blueprint('bot_users', __name__)

def get_all_bot_users():
    """Get all bot users from history.db"""
    bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
    users = []
    
    if not os.path.exists(bot_db_path):
        return users
    
    try:
        conn = sqlite3.connect(bot_db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        cur.execute("""
            SELECT u.*, 
                   (SELECT COUNT(*) FROM history h WHERE h.health_id = u.health_id) as screening_count,
                   (SELECT h.timestamp FROM history h WHERE h.health_id = u.health_id ORDER BY h.timestamp DESC LIMIT 1) as last_screening
            FROM users u
            ORDER BY u.created_at DESC
        """)
        users = [dict(row) for row in cur.fetchall()]
        conn.close()
    except Exception as e:
        print(f"Error fetching bot users: {e}")
    
    return users


@bot_users_bp.route('/')
@require_permission('view_ml_reports')
def list_bot_users():
    bot_users = get_all_bot_users()
    return render_template('bot_users/list.html', bot_users=bot_users)
