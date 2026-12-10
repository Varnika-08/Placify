import os
import secrets
import sys
from getpass import getpass
from pathlib import Path
from flask import Flask, abort, render_template, request, session, redirect, url_for
from markupsafe import Markup
from hmac import compare_digest

# Ensure current directory is in path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import Config
from database.db import check_db_connection, init_db, seed_db, create_admin_account
from services.notification_service import NotificationService

# Import all module Blueprints
from modules.auth import auth_bp
from modules.dashboard import dashboard_bp
from modules.profile import profile_bp
from modules.skills import skills_bp
from modules.internships import internships_bp
from modules.aptitude import aptitude_bp
from modules.hr_preparation import hr_bp
from modules.resume import resume_bp
from modules.readiness import readiness_bp
from modules.admin import admin_bp

def create_app(config_class=Config):
    """Application factory for Placify."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    def csrf_token():
        token = session.get('_csrf_token')
        if token is None:
            token = secrets.token_urlsafe(32)
            session['_csrf_token'] = token
        return token

    def csrf_field():
        return Markup('<input type="hidden" name="csrf_token" value="{}">'.format(csrf_token()))

    app.jinja_env.globals['csrf_token'] = csrf_token
    app.jinja_env.globals['csrf_field'] = csrf_field

    @app.before_request
    def protect_state_changes():
        if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            expected = session.get('_csrf_token', '')
            supplied = request.form.get('csrf_token', '') or request.headers.get('X-CSRF-Token', '')
            if not expected or not supplied or not compare_digest(expected, supplied):
                abort(400, description='The form security token is missing or expired. Refresh the page and try again.')

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(skills_bp)
    app.register_blueprint(internships_bp)
    app.register_blueprint(aptitude_bp)
    app.register_blueprint(hr_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(readiness_bp)
    app.register_blueprint(admin_bp)

    # Landing page route
    @app.route('/')
    def index():
        if session.get('student_id'):
            return redirect(url_for('dashboard.student_dashboard'))
        if session.get('admin_id'):
            return redirect(url_for('admin.admin_dashboard'))
        return render_template('index.html')

    # Notification & global template context
    @app.context_processor
    def inject_global_data():
        unread_count = 0
        student_id = session.get('student_id')
        if student_id:
            unread_count = NotificationService.get_unread_count(student_id)
        return {
            'unread_notifications_count': unread_count,
            'current_student_id': student_id,
            'current_student_name': session.get('student_name'),
            'current_admin_id': session.get('admin_id'),
            'current_admin_name': session.get('admin_name'),
            'app_title': 'Placify'
        }

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('base.html', error_code=404, error_message="Page Not Found"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('base.html', error_code=403, error_message="Access Forbidden"), 403

    @app.errorhandler(500)
    def internal_error(e):
        return render_template('base.html', error_code=500, error_message="Internal Server Error"), 500

    return app

app = create_app()

if __name__ == '__main__':
    # Verify MariaDB connection on startup
    connected, msg = check_db_connection()
    print("=" * 65)
    print("  PLACIFY – Student Skill Management & Placement Platform")
    print("  Tagline: Build Skills. Discover Opportunities. Get Placement Ready.")
    print("=" * 65)
    if connected:
        print(f" [DB STATUS]  {msg}")
    else:
        print(f" [DB WARNING] {msg}")
        print(" -> If MariaDB / MySQL is not started, start XAMPP or run mysqld.")

    # CLI actions
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        if command in ('init-db', 'init'):
            s_ok, s_msg = init_db()
            print(s_msg)
            if not s_ok:
                sys.exit(1)
            seed_ok, seed_msg = seed_db()
            print(seed_msg)
            sys.exit(0 if seed_ok else 1)
        elif command in ('seed-db', 'seed'):
            seed_ok, seed_msg = seed_db()
            print(seed_msg)
            sys.exit(0 if seed_ok else 1)
        elif command == 'create-admin':
            if len(sys.argv) < 4:
                print('Usage: python app.py create-admin <username> <email> [full-name]')
                sys.exit(2)
            user = sys.argv[2]
            email = sys.argv[3]
            pwd = getpass('New admin password (at least 12 characters): ')
            confirm_pwd = getpass('Confirm admin password: ')
            if pwd != confirm_pwd:
                print('Passwords do not match.')
                sys.exit(1)
            name = ' '.join(sys.argv[4:]) if len(sys.argv) > 4 else 'Placify Administrator'
            ok, res_msg = create_admin_account(user, email, pwd, name)
            print(res_msg)
            sys.exit(0 if ok else 1)
        elif command in ('check-db', 'check'):
            sys.exit(0 if connected else 1)

    port = int(os.environ.get('PORT', 5000))
    print(f" [APP READY]  Access portal at: http://127.0.0.1:{port}")
    print("=" * 65)
    app.run(host='0.0.0.0', port=port, debug=Config.DEBUG)
