import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-for-keratitis-sys'
    DATABASE = os.path.join(os.path.dirname(__file__), 'db', 'hospital.db')
    HISTORY_DB = os.path.join(os.path.dirname(__file__), '..', 'history.db')
