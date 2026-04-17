import sqlite3
from datetime import datetime
from config.settings import DB_PATH


# -------------------------
# DATABASE (SQLite)
# -------------------------
DB_PATH = "history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Users table (Health ID + profile)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            health_id TEXT PRIMARY KEY,
            telegram_id INTEGER,
            name TEXT,
            age INTEGER,
            blood_group TEXT,
            medical_notes TEXT,
            created_at TEXT
        )
    """)

    # History table linked to Health ID
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS history (
            health_id TEXT,
            timestamp TEXT,
            condition TEXT,
            confidence REAL,
            risk TEXT
        )
    """)

    # Feedback table (Human-in-the-loop)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS feedback (
        health_id TEXT,
        timestamp TEXT,
        predicted_condition TEXT,
        confidence REAL,
        user_feedback TEXT
    )
""")


    conn.commit()
    conn.close()


init_db()

def get_user_by_telegram(telegram_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT health_id, name FROM users WHERE telegram_id=?",
        (telegram_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row

def is_health_id_taken(health_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT 1 FROM users WHERE health_id=?",
        (health_id,)
    )
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def save_history(health_id, condition, confidence, risk):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO history VALUES (?, ?, ?, ?, ?)",
        (
            health_id,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            condition,
            confidence,
            risk
        )
    )
    conn.commit()
    conn.close()


def save_feedback(health_id, condition, confidence, feedback):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO feedback VALUES (?, ?, ?, ?, ?)",
        (
            health_id,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            condition,
            confidence,
            feedback
        )
    )
    conn.commit()
    conn.close()



def clear_history(health_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM history WHERE health_id=?",
        (health_id,)
    )
    conn.commit()
    conn.close()


