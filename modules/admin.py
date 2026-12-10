import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort, current_app
from werkzeug.security import check_password_hash
from modules.auth import admin_required
from database.db import get_db
from services.notification_service import NotificationService
from services.otp_service import OTPService
from modules.email_service import EmailService

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def _admin_demo_otp():
    if not current_app.config.get('SIMULATE_EMAIL', False):
        return None
    email = session.get('pending_admin_email')
    return OTPService.get_demo_otp(email, 'admin_login') if email else None

def _issue_admin_login_otp(admin):
    raw_otp, success, message = OTPService.create_verification_record(
        email=admin['email'],
        verification_type='admin_login',
        pending_data={'admin_id': admin['id']},
        expiry_minutes=10
    )
    if not success:
        return False, message

    sent, message = EmailService.send_admin_login_otp(
        admin['email'],
        admin['full_name'],
        raw_otp
    )
    if not sent:
        return False, message

    if current_app.config.get('SIMULATE_EMAIL', False):
        OTPService.store_demo_otp(admin['email'], 'admin_login', raw_otp)
    return True, "Verification code sent."

@admin_bp.route('/login', methods=['GET', 'POST'])
def admin_login():
    """Secure administrative authentication portal."""
    if session.get('admin_id'):
        return redirect(url_for('admin.admin_dashboard'))
    if session.get('pending_admin_id'):
        return redirect(url_for('admin.verify_admin_otp'))

    if request.method == 'POST':
        username_or_email = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username_or_email or not password:
            flash('Please enter your administrator username and password.', 'danger')
            return render_template('admin/admin_login.html')

        with get_db() as (cursor, conn):
            cursor.execute(
                "SELECT * FROM admins WHERE username = %s OR email = %s",
                (username_or_email, username_or_email)
            )
            admin = cursor.fetchone()

            if not admin or not check_password_hash(admin['password_hash'], password):
                flash('Invalid administrator credentials.', 'danger')
                return render_template('admin/admin_login.html')

            session.clear()
            session['pending_admin_id'] = admin['id']
            session['pending_admin_email'] = admin['email']
            ok, message = _issue_admin_login_otp(admin)
            if not ok:
                session.clear()
                flash(f"Could not send administrator verification code: {message}", 'danger')
                return render_template('admin/admin_login.html')

            flash('A sign-in verification code has been sent to your administrator email.', 'info')
            return redirect(url_for('admin.verify_admin_otp'))

    return render_template('admin/admin_login.html')

@admin_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_admin_otp():
    admin_id = session.get('pending_admin_id')
    email = session.get('pending_admin_email')
    if not admin_id or not email:
        flash('No administrator sign-in is pending. Please sign in again.', 'warning')
        return redirect(url_for('admin.admin_login'))

    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()
        is_valid, message, pending_data = OTPService.verify_otp(
            email=email,
            submitted_otp=otp,
            verification_type='admin_login'
        )
        if not is_valid:
            flash(message, 'danger')
            return render_template(
                'admin/admin_verify_otp.html',
                email=email,
                demo_otp=_admin_demo_otp()
            )

        if not pending_data or pending_data.get('admin_id') != admin_id:
            session.clear()
            flash('Administrator verification expired. Please sign in again.', 'warning')
            return redirect(url_for('admin.admin_login'))

        with get_db() as (cursor, conn):
            cursor.execute(
                "SELECT id, username, full_name FROM admins WHERE id = %s AND email = %s",
                (admin_id, email)
            )
            admin = cursor.fetchone()

        if not admin:
            session.clear()
            flash('Administrator account was not found. Please sign in again.', 'danger')
            return redirect(url_for('admin.admin_login'))

        session.clear()
        session['admin_id'] = admin['id']
        session['admin_username'] = admin['username']
        session['admin_name'] = admin['full_name']
        session['role'] = 'admin'
        flash(f"Welcome to Placify Admin Panel, {admin['full_name']}!", 'success')
        return redirect(url_for('admin.admin_dashboard'))

    return render_template(
        'admin/admin_verify_otp.html',
        email=email,
        demo_otp=_admin_demo_otp()
    )

@admin_bp.route('/resend-otp', methods=['POST'])
def resend_admin_otp():
    admin_id = session.get('pending_admin_id')
    email = session.get('pending_admin_email')
    if not admin_id or not email:
        flash('No administrator sign-in is pending. Please sign in again.', 'warning')
        return redirect(url_for('admin.admin_login'))

    with get_db() as (cursor, conn):
        cursor.execute(
            "SELECT id, email, full_name FROM admins WHERE id = %s AND email = %s",
            (admin_id, email)
        )
        admin = cursor.fetchone()

    if not admin:
        session.clear()
        flash('Administrator account was not found. Please sign in again.', 'danger')
        return redirect(url_for('admin.admin_login'))

    ok, message = _issue_admin_login_otp(admin)
    if ok:
        flash('A fresh administrator verification code has been sent.', 'info')
    else:
        flash(f"Could not resend administrator verification code: {message}", 'danger')
    return redirect(url_for('admin.verify_admin_otp'))

@admin_bp.route('/cancel-login', methods=['POST'])
def cancel_admin_login():
    session.clear()
    flash('Administrator sign-in was cancelled.', 'info')
    return redirect(url_for('admin.admin_login'))

@admin_bp.route('/logout', methods=['POST'])
def admin_logout():
    """Admin logout."""
    session.clear()
    flash('Admin session ended safely.', 'info')
    return redirect(url_for('admin.admin_login'))

@admin_bp.route('/dashboard')
@admin_required
def admin_dashboard():
    """Main administrative dashboard with real-time analytics from MariaDB."""
    with get_db() as (cursor, conn):
        # 1. Total Students
        cursor.execute("SELECT COUNT(*) AS total_students FROM students WHERE is_verified = TRUE")
        total_students = cursor.fetchone()['total_students']

        # 2. Total Internships
        cursor.execute("SELECT COUNT(*) AS total_internships, SUM(CASE WHEN status='Open' THEN 1 ELSE 0 END) AS active_internships FROM internships")
        internship_counts = cursor.fetchone()
        total_internships = internship_counts['total_internships'] or 0
        active_internships = internship_counts['active_internships'] or 0

        # 3. Application Counts
        cursor.execute("""
            SELECT 
                COUNT(*) AS total_apps,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_apps,
                SUM(CASE WHEN status = 'Shortlisted' THEN 1 ELSE 0 END) AS shortlisted_apps,
                SUM(CASE WHEN status = 'Accepted' THEN 1 ELSE 0 END) AS accepted_apps,
                SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_apps
            FROM applications
        """)
        app_counts = cursor.fetchone()

        # 4. Recent Applications
        cursor.execute("""
            SELECT a.id, a.status, a.applied_at, s.full_name AS student_name, s.email AS student_email,
                   s.college, i.title, i.company_name
            FROM applications a
            JOIN students s ON a.student_id = s.id
            JOIN internships i ON a.internship_id = i.id
            ORDER BY a.applied_at DESC
            LIMIT 6
        """)
        recent_applications = cursor.fetchall()

        # 5. Top skills demand in internships
        cursor.execute("""
            SELECT sk.name, COUNT(ss.id) AS student_count
            FROM skills sk
            LEFT JOIN student_skills ss ON sk.id = ss.skill_id
            GROUP BY sk.id
            ORDER BY student_count DESC
            LIMIT 5
        """)
        top_skills = cursor.fetchall()

    return render_template(
        'admin/admin_dashboard.html',
        total_students=total_students,
        total_internships=total_internships,
        active_internships=active_internships,
        app_counts=app_counts,
        recent_applications=recent_applications,
        top_skills=top_skills
    )

# ----------------- MANAGE STUDENTS -----------------
@admin_bp.route('/students')
@admin_required
def manage_students():
    """View and search student profiles."""
    search_q = request.args.get('q', '').strip()
    dept_filter = request.args.get('dept', '').strip()

    sql = """
        SELECT s.id, s.full_name, s.email, s.phone, s.college, s.department, s.graduation_year,
               s.is_verified, s.created_at, p.cgpa,
               (SELECT COUNT(*) FROM applications a WHERE a.student_id = s.id) AS application_count,
               (SELECT COUNT(*) FROM student_skills ss WHERE ss.student_id = s.id) AS skill_count
        FROM students s
        LEFT JOIN student_profiles p ON s.id = p.student_id
        WHERE 1=1
    """
    params = []

    if search_q:
        sql += " AND (s.full_name LIKE %s OR s.email LIKE %s OR s.college LIKE %s)"
        pat = f"%{search_q}%"
        params.extend([pat, pat, pat])

    if dept_filter:
        sql += " AND s.department = %s"
        params.append(dept_filter)

    sql += " ORDER BY s.created_at DESC"

    with get_db() as (cursor, conn):
        cursor.execute(sql, tuple(params))
        students = cursor.fetchall()

        cursor.execute("SELECT DISTINCT department FROM students ORDER BY department")
        departments = [d['department'] for d in cursor.fetchall() if d['department']]

    return render_template(
        'admin/manage_students.html',
        students=students,
        departments=departments,
        search_q=search_q,
        dept_filter=dept_filter
    )

# ----------------- MANAGE INTERNSHIPS -----------------
@admin_bp.route('/internships')
@admin_required
def manage_internships():
    """List all internships with applicant statistics."""
    with get_db() as (cursor, conn):
        cursor.execute("""
            SELECT i.*, 
                   COUNT(a.id) AS total_applications,
                   SUM(CASE WHEN a.status = 'Pending' THEN 1 ELSE 0 END) AS pending_apps,
                   SUM(CASE WHEN a.status = 'Accepted' THEN 1 ELSE 0 END) AS accepted_apps
            FROM internships i
            LEFT JOIN applications a ON i.id = a.internship_id
            GROUP BY i.id
            ORDER BY i.created_at DESC
        """)
        internships = cursor.fetchall()

    return render_template('admin/manage_internships.html', internships=internships)

@admin_bp.route('/internships/add', methods=['GET', 'POST'])
@admin_required
def add_internship():
    """Create a new internship opportunity."""
    if request.method == 'POST':
        company_name = request.form.get('company_name', '').strip()
        title = request.form.get('title', '').strip()
        job_role = request.form.get('job_role', '').strip()
        description = request.form.get('description', '').strip()
        requirements = request.form.get('requirements', '').strip()
        required_skills = request.form.get('required_skills', '').strip()
        eligibility_criteria = request.form.get('eligibility_criteria', '').strip()
        stipend = request.form.get('stipend', 'Unpaid').strip()
        location = request.form.get('location', 'Remote').strip()
        location_type = request.form.get('location_type', 'Remote')
        deadline = request.form.get('application_deadline', '')
        openings = request.form.get('openings', 1)

        if not all([company_name, title, job_role, description, deadline]):
            flash('Company, title, job role, description, and application deadline are required.', 'danger')
            return render_template('admin/add_internship.html', form_data=request.form)

        try:
            openings_val = int(openings)
        except ValueError:
            openings_val = 1

        admin_id = session['admin_id']

        with get_db() as (cursor, conn):
            cursor.execute("""
                INSERT INTO internships 
                (company_name, title, job_role, description, requirements, required_skills,
                 eligibility_criteria, stipend, location, location_type, application_deadline, openings, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                company_name, title, job_role, description, requirements, required_skills,
                eligibility_criteria, stipend, location, location_type, deadline, openings_val, admin_id
            ))

        flash(f"Internship '{title}' at {company_name} published successfully!", 'success')
        return redirect(url_for('admin.manage_internships'))

    return render_template('admin/add_internship.html', form_data={})

@admin_bp.route('/internships/<int:internship_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_internship(internship_id):
    """Edit existing internship details."""
    with get_db() as (cursor, conn):
        cursor.execute("SELECT * FROM internships WHERE id = %s", (internship_id,))
        internship = cursor.fetchone()

        if not internship:
            flash('Internship not found.', 'danger')
            return redirect(url_for('admin.manage_internships'))

        if request.method == 'POST':
            company_name = request.form.get('company_name', '').strip()
            title = request.form.get('title', '').strip()
            job_role = request.form.get('job_role', '').strip()
            description = request.form.get('description', '').strip()
            requirements = request.form.get('requirements', '').strip()
            required_skills = request.form.get('required_skills', '').strip()
            eligibility_criteria = request.form.get('eligibility_criteria', '').strip()
            stipend = request.form.get('stipend', 'Unpaid').strip()
            location = request.form.get('location', 'Remote').strip()
            location_type = request.form.get('location_type', 'Remote')
            deadline = request.form.get('application_deadline', '')
            openings = request.form.get('openings', 1)
            status = request.form.get('status', 'Open')

            try:
                openings_val = int(openings)
            except ValueError:
                openings_val = 1

            cursor.execute("""
                UPDATE internships SET
                    company_name = %s, title = %s, job_role = %s, description = %s,
                    requirements = %s, required_skills = %s, eligibility_criteria = %s,
                    stipend = %s, location = %s, location_type = %s,
                    application_deadline = %s, openings = %s, status = %s
                WHERE id = %s
            """, (
                company_name, title, job_role, description, requirements, required_skills,
                eligibility_criteria, stipend, location, location_type, deadline, openings_val, status, internship_id
            ))

            flash(f"Internship '{title}' updated successfully.", 'success')
            return redirect(url_for('admin.manage_internships'))

    return render_template('admin/add_internship.html', form_data=internship, is_edit=True)

@admin_bp.route('/internships/<int:internship_id>/delete', methods=['POST'])
@admin_required
def delete_internship(internship_id):
    """Delete an internship opportunity."""
    with get_db() as (cursor, conn):
        cursor.execute("DELETE FROM internships WHERE id = %s", (internship_id,))

    flash('Internship deleted successfully.', 'info')
    return redirect(url_for('admin.manage_internships'))

# ----------------- APPLICATION REVIEW – CRITICAL FUNCTIONALITY -----------------
@admin_bp.route('/applications')
@admin_required
def list_applications():
    """Application management table with status filtering."""
    status_filter = request.args.get('status', '').strip()
    company_filter = request.args.get('company', '').strip()

    sql = """
        SELECT a.id AS application_id, a.status, a.applied_at,
               s.id AS student_id, s.full_name AS student_name, s.email AS student_email, s.college, s.department,
               i.id AS internship_id, i.title AS internship_role, i.company_name AS company,
               (SELECT remarks FROM application_reviews WHERE application_id = a.id ORDER BY id DESC LIMIT 1) AS last_remarks
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN internships i ON a.internship_id = i.id
        WHERE 1=1
    """
    params = []

    if status_filter:
        sql += " AND a.status = %s"
        params.append(status_filter)

    if company_filter:
        sql += " AND i.company_name = %s"
        params.append(company_filter)

    sql += " ORDER BY a.applied_at DESC"

    with get_db() as (cursor, conn):
        cursor.execute(sql, tuple(params))
        applications = cursor.fetchall()

        cursor.execute("SELECT DISTINCT company_name FROM internships ORDER BY company_name")
        companies = [c['company_name'] for c in cursor.fetchall()]

    return render_template(
        'admin/applications.html',
        applications=applications,
        companies=companies,
        status_filter=status_filter,
        company_filter=company_filter
    )

@admin_bp.route('/applications/<int:application_id>')
@admin_required
def application_details(application_id):
    """View complete candidate application: profile, academic, skills, resume, and review history."""
    with get_db() as (cursor, conn):
        # 1. Application + Student + Internship
        cursor.execute("""
            SELECT a.id AS application_id, a.status, a.applied_at, a.cover_letter, a.resume_id,
                   s.id AS student_id, s.full_name, s.email, s.phone, s.college, s.department, s.graduation_year,
                   p.cgpa, p.bio, p.linkedin_url, p.github_url, p.portfolio_url,
                   i.id AS internship_id, i.title, i.company_name, i.job_role, i.stipend, i.location,
                   i.description AS internship_description, i.required_skills, i.eligibility_criteria,
                   r.file_path AS resume_path, r.completion_percentage AS resume_completion
            FROM applications a
            JOIN students s ON a.student_id = s.id
            LEFT JOIN student_profiles p ON s.id = p.student_id
            JOIN internships i ON a.internship_id = i.id
            LEFT JOIN resumes r ON a.student_id = r.student_id
            WHERE a.id = %s
        """, (application_id,))
        app_data = cursor.fetchone()

        if not app_data:
            flash('Application not found.', 'danger')
            return redirect(url_for('admin.list_applications'))

        # 2. Student Skills
        cursor.execute("""
            SELECT sk.name, sk.category, ss.proficiency, ss.years_of_experience
            FROM student_skills ss
            JOIN skills sk ON ss.skill_id = sk.id
            WHERE ss.student_id = %s
            ORDER BY sk.category DESC, ss.proficiency DESC
        """, (app_data['student_id'],))
        skills = cursor.fetchall()

        # 3. Application Review History
        cursor.execute("""
            SELECT ar.*, adm.full_name AS reviewer_name, adm.username AS reviewer_username
            FROM application_reviews ar
            JOIN admins adm ON ar.admin_id = adm.id
            WHERE ar.application_id = %s
            ORDER BY ar.reviewed_at DESC
        """, (application_id,))
        review_history = cursor.fetchall()

    return render_template(
        'admin/application_details.html',
        app=app_data,
        skills=skills,
        review_history=review_history
    )

@admin_bp.route('/applications/<int:application_id>/review', methods=['POST'])
@admin_required
def review_application(application_id):
    """
    Handle ACCEPT, REJECT, or SHORTLIST action.
    Updates database, logs review history, and dispatches email notification.
    """
    new_status = request.form.get('status', '').strip()
    remarks = request.form.get('remarks', '').strip()
    admin_id = session['admin_id']

    if new_status not in ['Accepted', 'Rejected', 'Shortlisted']:
        flash('Invalid status action.', 'danger')
        return redirect(url_for('admin.application_details', application_id=application_id))

    with get_db() as (cursor, conn):
        # Fetch current application details
        cursor.execute("""
            SELECT a.status, a.student_id, s.full_name, s.email, i.title, i.company_name
            FROM applications a
            JOIN students s ON a.student_id = s.id
            JOIN internships i ON a.internship_id = i.id
            WHERE a.id = %s
        """, (application_id,))
        app_info = cursor.fetchone()

        if not app_info:
            flash('Application not found.', 'danger')
            return redirect(url_for('admin.list_applications'))

        previous_status = app_info['status']

        # Update applications table
        cursor.execute("""
            UPDATE applications 
            SET status = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (new_status, application_id))

        # Record in application_reviews history table
        cursor.execute("""
            INSERT INTO application_reviews (application_id, admin_id, previous_status, new_status, remarks)
            VALUES (%s, %s, %s, %s, %s)
        """, (application_id, admin_id, previous_status, new_status, remarks))

    # Send In-App Notification
    NotificationService.create_notification(
        student_id=app_info['student_id'],
        title=f"Application Update: {app_info['title']} - {new_status}",
        message=f"Your application for {app_info['title']} at {app_info['company_name']} has been updated to {new_status}." + (f" Notes: {remarks}" if remarks else ""),
        notif_type="success" if new_status in ['Accepted', 'Shortlisted'] else "danger"
    )

    # Send Email Notification via Gmail SMTP
    EmailService.send_application_status_email(
        recipient_email=app_info['email'],
        recipient_name=app_info['full_name'],
        internship_title=app_info['title'],
        company_name=app_info['company_name'],
        new_status=new_status,
        remarks=remarks
    )

    flash(f"Application has been successfully marked as '{new_status}' and the student was notified.", 'success')
    return redirect(url_for('admin.application_details', application_id=application_id))

# ----------------- MANAGE APTITUDE QUESTIONS -----------------
@admin_bp.route('/aptitude', methods=['GET'])
@admin_required
def manage_aptitude():
    """List and manage all aptitude questions."""
    category_filter = request.args.get('category', '')
    with get_db() as (cursor, conn):
        if category_filter:
            cursor.execute("SELECT * FROM aptitude_questions WHERE category = %s ORDER BY id DESC", (category_filter,))
        else:
            cursor.execute("SELECT * FROM aptitude_questions ORDER BY category, id DESC")
        questions = cursor.fetchall()
    return render_template('admin/manage_aptitude.html', questions=questions, category_filter=category_filter)

@admin_bp.route('/aptitude/add', methods=['POST'])
@admin_required
def add_aptitude_question():
    """Add a new aptitude question."""
    category = request.form.get('category')
    question_text = request.form.get('question_text', '').strip()
    option_a = request.form.get('option_a', '').strip()
    option_b = request.form.get('option_b', '').strip()
    option_c = request.form.get('option_c', '').strip()
    option_d = request.form.get('option_d', '').strip()
    correct_option = request.form.get('correct_option')
    explanation = request.form.get('explanation', '').strip()
    difficulty = request.form.get('difficulty', 'Medium')

    if not all([category, question_text, option_a, option_b, option_c, option_d, correct_option]):
        flash('All question fields and the correct option are required.', 'danger')
        return redirect(url_for('admin.manage_aptitude'))

    with get_db() as (cursor, conn):
        cursor.execute("""
            INSERT INTO aptitude_questions 
            (category, question_text, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (category, question_text, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty))

    flash('Aptitude question added successfully.', 'success')
    return redirect(url_for('admin.manage_aptitude'))

@admin_bp.route('/aptitude/<int:question_id>/edit', methods=['POST'])
@admin_required
def edit_aptitude_question(question_id):
    """Edit an existing aptitude question."""
    category = request.form.get('category')
    question_text = request.form.get('question_text', '').strip()
    option_a = request.form.get('option_a', '').strip()
    option_b = request.form.get('option_b', '').strip()
    option_c = request.form.get('option_c', '').strip()
    option_d = request.form.get('option_d', '').strip()
    correct_option = request.form.get('correct_option')
    explanation = request.form.get('explanation', '').strip()
    difficulty = request.form.get('difficulty', 'Medium')

    if not all([category, question_text, option_a, option_b, option_c, option_d, correct_option]):
        flash('All question fields and correct option are required.', 'danger')
        return redirect(url_for('admin.manage_aptitude'))

    with get_db() as (cursor, conn):
        cursor.execute("""
            UPDATE aptitude_questions SET
                category = %s, question_text = %s, option_a = %s, option_b = %s,
                option_c = %s, option_d = %s, correct_option = %s, explanation = %s, difficulty = %s
            WHERE id = %s
        """, (category, question_text, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty, question_id))

    flash('Aptitude question updated successfully.', 'success')
    return redirect(url_for('admin.manage_aptitude'))

@admin_bp.route('/aptitude/<int:question_id>/delete', methods=['POST'])
@admin_required
def delete_aptitude_question(question_id):
    """Delete an aptitude question."""
    with get_db() as (cursor, conn):
        cursor.execute("DELETE FROM aptitude_questions WHERE id = %s", (question_id,))
    flash('Question deleted successfully.', 'info')
    return redirect(url_for('admin.manage_aptitude'))

# ----------------- MANAGE HR QUESTIONS -----------------
@admin_bp.route('/hr', methods=['GET'])
@admin_required
def manage_hr_questions():
    """List and manage HR interview question bank."""
    with get_db() as (cursor, conn):
        cursor.execute("SELECT * FROM hr_questions ORDER BY id ASC")
        questions = cursor.fetchall()
    return render_template('admin/manage_hr_questions.html', questions=questions)

@admin_bp.route('/hr/add', methods=['POST'])
@admin_required
def add_hr_question():
    """Add a new HR interview question."""
    title = request.form.get('question_title', '').strip()
    category = request.form.get('category', '').strip()
    sample_answer = request.form.get('sample_answer', '').strip()
    tips = request.form.get('answer_tips', '').strip()

    if not all([title, category, sample_answer]):
        flash('Question title, category, and sample answer are required.', 'danger')
        return redirect(url_for('admin.manage_hr_questions'))

    with get_db() as (cursor, conn):
        cursor.execute("""
            INSERT INTO hr_questions (question_title, category, sample_answer, answer_tips)
            VALUES (%s, %s, %s, %s)
        """, (title, category, sample_answer, tips))

    flash('HR interview question added successfully.', 'success')
    return redirect(url_for('admin.manage_hr_questions'))

@admin_bp.route('/hr/<int:question_id>/edit', methods=['POST'])
@admin_required
def edit_hr_question(question_id):
    """Edit an existing HR question."""
    title = request.form.get('question_title', '').strip()
    category = request.form.get('category', '').strip()
    sample_answer = request.form.get('sample_answer', '').strip()
    tips = request.form.get('answer_tips', '').strip()

    if not all([title, category, sample_answer]):
        flash('Question title, category, and sample answer are required.', 'danger')
        return redirect(url_for('admin.manage_hr_questions'))

    with get_db() as (cursor, conn):
        cursor.execute("""
            UPDATE hr_questions SET
                question_title = %s, category = %s, sample_answer = %s, answer_tips = %s
            WHERE id = %s
        """, (title, category, sample_answer, tips, question_id))

    flash('HR question updated successfully.', 'success')
    return redirect(url_for('admin.manage_hr_questions'))

@admin_bp.route('/hr/<int:question_id>/delete', methods=['POST'])
@admin_required
def delete_hr_question(question_id):
    """Delete an HR question."""
    with get_db() as (cursor, conn):
        cursor.execute("DELETE FROM hr_questions WHERE id = %s", (question_id,))
    flash('HR question deleted.', 'info')
    return redirect(url_for('admin.manage_hr_questions'))
