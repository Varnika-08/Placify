from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from modules.auth import student_required
from database.db import get_db
from services.readiness_service import ReadinessService
from services.notification_service import NotificationService
from modules.email_service import EmailService

internships_bp = Blueprint('internships', __name__)

@internships_bp.route('/internships', methods=['GET'])
@student_required
def list_internships():
    """Browse and filter available internships."""
    student_id = session['student_id']
    search_query = request.args.get('q', '').strip()
    role_filter = request.args.get('role', '').strip()
    location_filter = request.args.get('location_type', '').strip()

    sql = """
        SELECT i.*, 
               (SELECT a.status FROM applications a WHERE a.internship_id = i.id AND a.student_id = %s) AS student_app_status
        FROM internships i
        WHERE i.status = 'Open'
    """
    params = [student_id]

    if search_query:
        sql += " AND (i.company_name LIKE %s OR i.title LIKE %s OR i.required_skills LIKE %s)"
        pattern = f"%{search_query}%"
        params.extend([pattern, pattern, pattern])

    if role_filter:
        sql += " AND i.job_role = %s"
        params.append(role_filter)

    if location_filter:
        sql += " AND i.location_type = %s"
        params.append(location_filter)

    sql += " ORDER BY i.created_at DESC"

    with get_db() as (cursor, conn):
        cursor.execute(sql, tuple(params))
        internships = cursor.fetchall()

        # Fetch unique roles for filter dropdown
        cursor.execute("SELECT DISTINCT job_role FROM internships WHERE status = 'Open' ORDER BY job_role")
        roles = [r['job_role'] for r in cursor.fetchall()]

    return render_template(
        'internships/internship_list.html',
        internships=internships,
        roles=roles,
        search_query=search_query,
        role_filter=role_filter,
        location_filter=location_filter
    )

@internships_bp.route('/internships/<int:internship_id>', methods=['GET'])
@student_required
def internship_details(internship_id):
    """View complete internship requirements, eligibility and status."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("SELECT * FROM internships WHERE id = %s", (internship_id,))
        internship = cursor.fetchone()

        if not internship:
            flash('Internship not found.', 'danger')
            return redirect(url_for('internships.list_internships'))

        # Check existing application
        cursor.execute(
            "SELECT * FROM applications WHERE internship_id = %s AND student_id = %s",
            (internship_id, student_id)
        )
        existing_app = cursor.fetchone()

        # Student skills match check
        cursor.execute("""
            SELECT sk.name FROM student_skills ss
            JOIN skills sk ON ss.skill_id = sk.id
            WHERE ss.student_id = %s
        """, (student_id,))
        student_skill_names = [r['name'].lower() for r in cursor.fetchall()]

    required_skills_list = [s.strip() for s in (internship.get('required_skills') or '').split(',') if s.strip()]
    matched_skills = [s for s in required_skills_list if s.lower() in student_skill_names]

    return render_template(
        'internships/internship_details.html',
        internship=internship,
        existing_app=existing_app,
        required_skills_list=required_skills_list,
        matched_skills=matched_skills
    )

@internships_bp.route('/internships/<int:internship_id>/apply', methods=['GET', 'POST'])
@student_required
def apply_internship(internship_id):
    """Submit internship application with cover note."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("SELECT * FROM internships WHERE id = %s AND status = 'Open'", (internship_id,))
        internship = cursor.fetchone()

        if not internship:
            flash('This internship is no longer accepting applications.', 'danger')
            return redirect(url_for('internships.list_internships'))

        # Duplicate check
        cursor.execute(
            "SELECT id FROM applications WHERE student_id = %s AND internship_id = %s",
            (student_id, internship_id)
        )
        if cursor.fetchone():
            flash('You have already applied for this internship position.', 'warning')
            return redirect(url_for('internships.my_applications'))

        # Student details & resume check
        cursor.execute("SELECT * FROM students WHERE id = %s", (student_id,))
        student = cursor.fetchone()
        cursor.execute("SELECT id, completion_percentage, file_path FROM resumes WHERE student_id = %s", (student_id,))
        resume = cursor.fetchone()

    if request.method == 'POST':
        cover_letter = request.form.get('cover_letter', '').strip()

        with get_db() as (cursor, conn):
            cursor.execute("""
                INSERT INTO applications (student_id, internship_id, cover_letter, resume_id, status)
                VALUES (%s, %s, %s, %s, 'Pending')
            """, (student_id, internship_id, cover_letter, resume['id'] if resume else None))
            application_id = cursor.lastrowid

        # In-app notification
        NotificationService.create_notification(
            student_id=student_id,
            title=f"Applied for {internship['title']}",
            message=f"Your application for {internship['title']} at {internship['company_name']} has been submitted successfully.",
            notif_type="success"
        )

        # Dispatch confirmation email via Gmail SMTP
        EmailService.send_application_submitted_email(
            recipient_email=student['email'],
            recipient_name=student['full_name'],
            internship_title=internship['title'],
            company_name=internship['company_name']
        )

        # Recalculate placement readiness
        ReadinessService.calculate_readiness(student_id)

        flash(f"Application submitted successfully for {internship['title']} at {internship['company_name']}!", 'success')
        return redirect(url_for('internships.my_applications'))

    return render_template(
        'internships/apply.html',
        internship=internship,
        student=student,
        resume=resume
    )

@internships_bp.route('/my-applications', methods=['GET'])
@student_required
def my_applications():
    """Track student's internship applications and administrative review status."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("""
            SELECT a.id AS application_id, a.status, a.applied_at, a.updated_at, a.cover_letter,
                   i.id AS internship_id, i.title, i.company_name, i.job_role, i.location, i.stipend,
                   ar.remarks, ar.reviewed_at
            FROM applications a
            JOIN internships i ON a.internship_id = i.id
            LEFT JOIN (
                SELECT application_id, remarks, reviewed_at
                FROM application_reviews
                ORDER BY id DESC
            ) ar ON a.id = ar.application_id
            WHERE a.student_id = %s
            ORDER BY a.applied_at DESC
        """, (student_id,))
        applications = cursor.fetchall()

    return render_template('internships/my_applications.html', applications=applications)
