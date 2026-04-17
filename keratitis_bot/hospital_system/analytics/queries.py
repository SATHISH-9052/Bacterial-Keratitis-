import sqlite3

DB_PATH = "hospital.db"


def total_screenings():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM ml_reports")
    count = cur.fetchone()[0]
    conn.close()
    return count


def risk_distribution():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT risk_level, COUNT(*)
        FROM ml_reports
        GROUP BY risk_level
    """)
    data = cur.fetchall()
    conn.close()
    return dict(data)


def daily_screenings():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT DATE(created_at), COUNT(*)
        FROM ml_reports
        GROUP BY DATE(created_at)
        ORDER BY DATE(created_at)
    """)
    data = cur.fetchall()
    conn.close()
    return data


def feedback_accuracy():
    conn = sqlite3.connect("history.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT user_feedback, COUNT(*)
        FROM feedback
        GROUP BY user_feedback
    """)
    data = cur.fetchall()
    conn.close()
    return dict(data)
