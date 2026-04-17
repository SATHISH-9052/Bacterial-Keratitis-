import os
import sqlite3
from flask import Blueprint, jsonify, request, session, url_for
from db.database import execute_query

search_bp = Blueprint('search', __name__)

@search_bp.route('/search')
def search():
    if 'user_id' not in session:
        return jsonify([])
    
    q = request.args.get('q', '').strip()
    if len(q) < 2:
        return jsonify([])
    
    results = []
    query_pattern = f"%{q}%"
    
    # Search patients
    patients = execute_query("""
        SELECT patient_id, name, health_id, phone FROM patients 
        WHERE name LIKE ? OR health_id LIKE ? OR phone LIKE ?
        LIMIT 5
    """, (query_pattern, query_pattern, query_pattern), fetchall=True)
    
    for p in (patients or []):
        results.append({
            'name': p['name'],
            'type': 'Patient',
            'id': p['health_id'] or '',
            'icon': 'user',
            'url': url_for('patient.detail', id=p['patient_id'])
        })
    
    # Search staff (level 6+ only)
    if session.get('role_level', 0) >= 6:
        staff = execute_query("""
            SELECT s.staff_id, s.full_name, s.username, r.role_name 
            FROM staff s JOIN roles r ON s.role_id = r.role_id
            WHERE s.full_name LIKE ? OR s.username LIKE ?
            LIMIT 5
        """, (query_pattern, query_pattern), fetchall=True)
        
        for s in (staff or []):
            results.append({
                'name': s['full_name'],
                'type': s['role_name'],
                'id': f"STF-{s['staff_id']:03d}",
                'icon': 'user-shield',
                'url': url_for('staff.active_staff')
            })
    
    # Search bot users
    try:
        bot_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'keratitis_bot', 'history.db')
        if os.path.exists(bot_db_path):
            conn = sqlite3.connect(bot_db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT health_id, name FROM users WHERE name LIKE ? OR health_id LIKE ? LIMIT 3", (query_pattern, query_pattern))
            for u in cur.fetchall():
                results.append({
                    'name': u['name'] or 'Unknown',
                    'type': 'Bot User',
                    'id': u['health_id'] or '',
                    'icon': 'robot',
                    'url': url_for('bot_users.list_bot_users')
                })
            conn.close()
    except:
        pass
    
    return jsonify(results[:10])
