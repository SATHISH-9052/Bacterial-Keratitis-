from flask import Flask, redirect, url_for, render_template, session, request
from config import Config
from db.database import close_connection, execute_query

# Blueprints
from routes.auth_routes import auth_bp
from routes.dashboard_routes import dashboard_bp
from routes.staff_routes import staff_bp
from routes.patient_routes import patient_bp
from routes.medical_routes import medical_bp
from routes.lab_routes import lab_bp
from routes.ml_routes import ml_bp
from routes.analytics_routes import analytics_bp
from routes.whatsapp_routes import whatsapp_bp
from routes.search_routes import search_bp
from routes.settings_routes import settings_bp
from routes.bot_users_routes import bot_users_bp

app = Flask(__name__)
app.config.from_object(Config)
app.teardown_appcontext(close_connection)

# Register Blueprints
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(dashboard_bp, url_prefix='/')
app.register_blueprint(staff_bp, url_prefix='/staff')
app.register_blueprint(patient_bp, url_prefix='/patients')
app.register_blueprint(medical_bp, url_prefix='/medical')
app.register_blueprint(lab_bp, url_prefix='/lab')
app.register_blueprint(ml_bp, url_prefix='/ml')
app.register_blueprint(analytics_bp, url_prefix='/analytics')
app.register_blueprint(whatsapp_bp, url_prefix='/whatsapp')
app.register_blueprint(search_bp)
app.register_blueprint(settings_bp, url_prefix='/settings')
app.register_blueprint(bot_users_bp, url_prefix='/bot-users')

# Inject user info into all templates
@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        user = {
            'id': session['user_id'],
            'user_id': session['user_id'],
            'full_name': session['full_name'],
            'role_name': session['role_name'],
            'role_level': session['role_level']
        }
    return dict(current_user=user)

# Landing page (before login)
@app.route('/home')
def landing():
    if 'user_id' in session:
        return redirect(url_for('dashboard.index'))
    return render_template('landing.html')

# Error handlers
@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403

@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
