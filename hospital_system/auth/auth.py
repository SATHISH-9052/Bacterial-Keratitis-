import sqlite3
from db.database import get_connection

def login(username: str, password: str):
    """
    Authenticates staff and returns role_name if valid
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT roles.role_name
        FROM staff
        JOIN roles ON staff.role_id = roles.role_id
        WHERE staff.username = ? AND staff.password = ?
    """, (username, password))

    row = cursor.fetchone()
    conn.close()

    if row:
        return row[0]
    return None
