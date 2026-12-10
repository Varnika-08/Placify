import functools
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db
from services.otp_service import OTPService
from services.notification_service import NotificationService
from modules.email_service import EmailService

auth_bp = Blueprint('auth', __name__)

def _demo_otp(email, verification_type):
    if not current_app.config.get('SIMULATE_EMAIL', False):
        return None
    return OTPService.get_demo_otp(email, verification_type)

def student_required(view):
    """Decorator to require student session authentication."""
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if not session.get('student_id'):
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.path))
        return view(**kwargs)
    return wrapped_view

def admin_required(view):
    """Decorator to require administrator session authentication."""
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if not session.get('admin_id'):
            flash('Administrator authentication required.', 'danger')
            return redirect(url_for('admin.admin_login', next=request.path))
        return view(**kwargs)
    return wrapped_view

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Student Registration with personal email validation and OTP dispatch."""
    if session.get('student_id'):
        return redirect(url_for('dashboard.student_dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        college = request.form.get('college', '').strip()
        department = request.form.get('department', '').strip()
        graduation_year = request.form.get('graduation_year', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validations
        if not all([full_name, email, phone, college, department, graduation_year, password, confirm_password]):
            flash('All registration fields are required.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        if not re.match(email_regex, email):
            flash('Please provide a valid personal email address.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        try:
            grad_year_int = int(graduation_year)
            if grad_year_int < 2020 or grad_year_int > 2035:
                flash('Please enter a valid graduation year (e.g. 2025, 2026, 2027).', 'danger')
                return render_template('auth/register.html', form_data=request.form)
        except ValueError:
            flash('Graduation year must be a 4-digit number.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        # Check existing student in DB
        with get_db() as (cursor, conn):
            cursor.execute("SELECT id, is_verified FROM students WHERE email = %s", (email,))
            existing = cursor.fetchone()
            if existing and existing['is_verified']:
                flash('An account with this email address already exists. Please log in.', 'warning')
                return redirect(url_for('auth.login'))

        # Prepare payload
        pending_data = {
            'full_name': full_name,
            'email': email,
            'phone': phone,
            'college': college,
            'department': department,
            'graduation_year': grad_year_int,
            'password_hash': generate_password_hash(password)
        }

        # Generate OTP & Store in MariaDB
        raw_otp, success, msg = OTPService.create_verification_record(
            email=email,
            verification_type='registration',
            pending_data=pending_data,
            expiry_minutes=10
        )

        if not success:
            flash(f"Error generating verification code: {msg}", 'danger')
            return render_template('auth/register.html', form_data=request.form)

        # Send OTP via Gmail SMTP
        sent, send_msg = EmailService.send_registration_otp(email, full_name, raw_otp)
        if current_app.config.get('SIMULATE_EMAIL', False):
            OTPService.store_demo_otp(email, 'registration', raw_otp)

        # Set session state for verification page
        session['pending_email'] = email
        session['pending_name'] = full_name
        flash('A 6-digit verification code has been sent to your email. Enter it below to activate your account.', 'info')
        return redirect(url_for('auth.verify_email'))

    return render_template('auth/register.html', form_data={})

@auth_bp.route('/verify-email', methods=['GET', 'POST'])
def verify_email():
    """Verify 6-digit OTP to activate student account."""
    email = session.get('pending_email')
    if not email:
        flash('No pending registration found. Please register first.', 'warning')
        return redirect(url_for('auth.register'))

    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()

        is_valid, msg, pending_data = OTPService.verify_otp(
            email=email,
            submitted_otp=otp,
            verification_type='registration'
        )

        if not is_valid:
            flash(msg, 'danger')
            return render_template(
                'auth/verify_email.html',
                email=email,
                demo_otp=_demo_otp(email, 'registration')
            )

        # Create or update student record in MariaDB
        if not pending_data:
            flash('Registration session expired. Please register again.', 'danger')
            return redirect(url_for('auth.register'))

        try:
            with get_db() as (cursor, conn):
                cursor.execute("SELECT id FROM students WHERE email = %s", (email,))
                existing_student = cursor.fetchone()

                if existing_student:
                    student_id = existing_student['id']
                    cursor.execute("""
                        UPDATE students SET 
                            full_name = %s, phone = %s, college = %s, department = %s,
                            graduation_year = %s, password_hash = %s, is_verified = TRUE
                        WHERE id = %s
                    """, (
                        pending_data['full_name'], pending_data['phone'], pending_data['college'],
                        pending_data['department'], pending_data['graduation_year'],
                        pending_data['password_hash'], student_id
                    ))
                else:
                    cursor.execute("""
                        INSERT INTO students 
                        (full_name, email, phone, college, department, graduation_year, password_hash, is_verified)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE)
                    """, (
                        pending_data['full_name'], pending_data['email'], pending_data['phone'],
                        pending_data['college'], pending_data['department'], pending_data['graduation_year'],
                        pending_data['password_hash']
                    ))
                    student_id = cursor.lastrowid

                # Create profile if missing
                cursor.execute("INSERT IGNORE INTO student_profiles (student_id) VALUES (%s)", (student_id,))

            # Initial Welcome Notification (outside get_db transaction)
            NotificationService.create_notification(
                student_id=student_id,
                title="Welcome to Placify!",
                message="Your personal email has been successfully verified. Begin by exploring skills, open internships, and practice tests.",
                notif_type="success"
            )

            # Establish student session
            session.clear()
            session['student_id'] = student_id
            session['student_name'] = pending_data['full_name']
            session['student_email'] = pending_data['email']
            session['role'] = 'student'

            flash('Email successfully verified! Welcome to Placify.', 'success')
            return redirect(url_for('dashboard.student_dashboard'))

        except Exception as e:
            flash(f"Error finalizing account creation: {str(e)}", 'danger')
            return render_template(
                'auth/verify_email.html',
                email=email,
                demo_otp=_demo_otp(email, 'registration')
            )

    return render_template(
        'auth/verify_email.html',
        email=email,
        demo_otp=_demo_otp(email, 'registration')
    )

@auth_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    """Resend email verification OTP."""
    email = session.get('pending_email')
    full_name = session.get('pending_name', 'Student')

    if not email:
        flash('Session expired. Please restart registration.', 'warning')
        return redirect(url_for('auth.register'))

    with get_db() as (cursor, conn):
        cursor.execute("""
            SELECT pending_data FROM email_verification 
            WHERE email = %s AND verification_type = 'registration' 
            ORDER BY id DESC LIMIT 1
        """, (email,))
        record = cursor.fetchone()
        pending_data = None
        if record and record['pending_data']:
            import json
            pending_data = json.loads(record['pending_data'])

    raw_otp, success, msg = OTPService.create_verification_record(
        email=email,
        verification_type='registration',
        pending_data=pending_data,
        expiry_minutes=10
    )

    if success:
        EmailService.send_registration_otp(email, full_name, raw_otp)
        if current_app.config.get('SIMULATE_EMAIL', False):
            OTPService.store_demo_otp(email, 'registration', raw_otp)
        flash('A fresh 6-digit verification code has been dispatched to your email.', 'info')
    else:
        flash(f"Could not resend verification code: {msg}", 'danger')

    return redirect(url_for('auth.verify_email'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Student Login with password authentication."""
    if session.get('student_id'):
        return redirect(url_for('dashboard.student_dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Please enter both your registered email and password.', 'danger')
            return render_template('auth/login.html')

        with get_db() as (cursor, conn):
            cursor.execute("SELECT * FROM students WHERE email = %s", (email,))
            student = cursor.fetchone()

            if not student or not check_password_hash(student['password_hash'], password):
                flash('Invalid email or password. Please try again.', 'danger')
                return render_template('auth/login.html')

            if not student['is_verified']:
                # Resend OTP and redirect to verification
                raw_otp, _, _ = OTPService.create_verification_record(
                    email=student['email'],
                    verification_type='registration',
                    pending_data=student,
                    expiry_minutes=10
                )
                EmailService.send_registration_otp(student['email'], student['full_name'], raw_otp)
                if current_app.config.get('SIMULATE_EMAIL', False):
                    OTPService.store_demo_otp(student['email'], 'registration', raw_otp)
                session['pending_email'] = student['email']
                session['pending_name'] = student['full_name']
                flash('Your email is not yet verified. A fresh OTP has been sent. Please verify to continue.', 'warning')
                return redirect(url_for('auth.verify_email'))

            # Successful login
            session.clear()
            session['student_id'] = student['id']
            session['student_name'] = student['full_name']
            session['student_email'] = student['email']
            session['role'] = 'student'

            flash(f"Welcome back, {student['full_name']}!", 'success')
            next_url = request.args.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect(url_for('dashboard.student_dashboard'))

    return render_template('auth/login.html')

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Forgot Password workflow using email OTP."""
    step = request.args.get('step', '1')

    if request.method == 'POST':
        form_step = request.form.get('step', '1')

        if form_step == '1':
            email = request.form.get('email', '').strip().lower()
            if not email:
                flash('Please enter your registered email address.', 'danger')
                return render_template('auth/forgot_password.html', step='1')

            with get_db() as (cursor, conn):
                cursor.execute("SELECT id, full_name, email FROM students WHERE email = %s", (email,))
                student = cursor.fetchone()

                if not student:
                    # Generic friendly message to prevent email enumeration
                    flash('If this email is registered in Placify, a password reset code has been sent.', 'info')
                    return redirect(url_for('auth.forgot_password', step='2', email=email))

                # Generate reset OTP
                raw_otp, success, msg = OTPService.create_verification_record(
                    email=email,
                    verification_type='password_reset',
                    pending_data={'student_id': student['id']},
                    expiry_minutes=10
                )

                if success:
                    EmailService.send_password_reset_otp(email, student['full_name'], raw_otp)
                    if current_app.config.get('SIMULATE_EMAIL', False):
                        OTPService.store_demo_otp(email, 'password_reset', raw_otp)
                    flash('A 6-digit password reset code has been sent to your email.', 'info')
                    return redirect(url_for('auth.forgot_password', step='2', email=email))
                else:
                    flash('Could not generate reset code. Please try again.', 'danger')
                    return render_template('auth/forgot_password.html', step='1')

        elif form_step == '2':
            email = request.form.get('email', '').strip().lower()
            otp = request.form.get('otp', '').strip()
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not all([email, otp, new_password, confirm_password]):
                flash('Please fill in all reset fields.', 'danger')
                return render_template(
                    'auth/forgot_password.html',
                    step='2',
                    email=email,
                    demo_otp=_demo_otp(email, 'password_reset')
                )

            if new_password != confirm_password:
                flash('New passwords do not match.', 'danger')
                return render_template(
                    'auth/forgot_password.html',
                    step='2',
                    email=email,
                    demo_otp=_demo_otp(email, 'password_reset')
                )

            if len(new_password) < 6:
                flash('Password must be at least 6 characters.', 'danger')
                return render_template(
                    'auth/forgot_password.html',
                    step='2',
                    email=email,
                    demo_otp=_demo_otp(email, 'password_reset')
                )

            is_valid, msg, pending_data = OTPService.verify_otp(
                email=email,
                submitted_otp=otp,
                verification_type='password_reset'
            )

            if not is_valid:
                flash(msg, 'danger')
                return render_template(
                    'auth/forgot_password.html',
                    step='2',
                    email=email,
                    demo_otp=_demo_otp(email, 'password_reset')
                )

            # Update password in MariaDB
            new_hash = generate_password_hash(new_password)
            with get_db() as (cursor, conn):
                cursor.execute("UPDATE students SET password_hash = %s WHERE email = %s", (new_hash, email))

            flash('Password reset successfully. You can now log in with your new password.', 'success')
            return redirect(url_for('auth.login'))

    email_param = request.args.get('email', '')
    return render_template(
        'auth/forgot_password.html',
        step=step,
        email=email_param,
        demo_otp=_demo_otp(email_param, 'password_reset') if email_param else None
    )

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Clear student session and logout."""
    session.pop('student_id', None)
    session.pop('student_name', None)
    session.pop('student_email', None)
    if session.get('role') == 'student':
        session.pop('role', None)
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('auth.login'))
