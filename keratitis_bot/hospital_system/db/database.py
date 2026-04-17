import sqlite3
import os
from flask import g
from werkzeug.local import LocalProxy

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hospital.db')
HISTORY_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '..', 'keratitis_bot', 'history.db')

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

def get_history_db():
    db = getattr(g, '_history_database', None)
    if db is None:
        db = g._history_database = sqlite3.connect(HISTORY_DB)
        db.row_factory = sqlite3.Row
    return db

def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()
        
    hist_db = getattr(g, '_history_database', None)
    if hist_db is not None:
        hist_db.close()

# Utilities for direct execution (outside request context)
def execute_query(query, args=(), fetchone=False, fetchall=False, commit=False):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, args)
    
    result = None
    if fetchone:
        result = cur.fetchone()
    elif fetchall:
        result = cur.fetchall()
        
    if commit:
        conn.commit()
    
    conn.close()
    return result
