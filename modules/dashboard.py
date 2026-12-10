from flask import Blueprint, render_template, session, redirect, url_for
from modules.auth import student_required
from database.db import get_db
from services.readiness_service import ReadinessService
from services.resume_service import ResumeService

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@student_required
def student_dashboard():
    """Main Student Dashboard with metrics, charts, and application feed."""
    student_id = session['student_id']

    # 1. Placement Readiness calculation
    readiness = ReadinessService.calculate_readiness(student_id)

    with get_db() as (cursor, conn):
        # 2. Student Profile Details
        cursor.execute("""
            SELECT s.*, p.cgpa, p.bio, p.linkedin_url, p.github_url
            FROM students s
            LEFT JOIN student_profiles p ON s.id = p.student_id
            WHERE s.id = %s
        """, (student_id,))
        student = cursor.fetchone()

        # 3. Total Skills Count (Technical vs Soft)
        cursor.execute("""
            SELECT 
                COUNT(*) AS total_skills,
                SUM(CASE WHEN sk.category = 'technical' THEN 1 ELSE 0 END) AS tech_count,
                SUM(CASE WHEN sk.category = 'soft' THEN 1 ELSE 0 END) AS soft_count
            FROM student_skills ss
            JOIN skills sk ON ss.skill_id = sk.id
            WHERE ss.student_id = %s
        """, (student_id,))
        skills_summary = cursor.fetchone() or {'total_skills': 0, 'tech_count': 0, 'soft_count': 0}

        # 4. Applications Count & Breakdown
        cursor.execute("""
            SELECT 
                COUNT(*) AS total_apps,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN status = 'Shortlisted' THEN 1 ELSE 0 END) AS shortlisted_count,
                SUM(CASE WHEN status = 'Accepted' THEN 1 ELSE 0 END) AS accepted_count,
                SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_count
            FROM applications
            WHERE student_id = %s
        """, (student_id,))
        app_summary = cursor.fetchone() or {'total_apps': 0, 'pending_count': 0, 'shortlisted_count': 0, 'accepted_count': 0, 'rejected_count': 0}

        # 5. Recent Internship Applications
        cursor.execute("""
            SELECT a.id, a.status, a.applied_at, i.title, i.company_name, i.location, i.stipend
            FROM applications a
            JOIN internships i ON a.internship_id = i.id
            WHERE a.student_id = %s
            ORDER BY a.applied_at DESC
            LIMIT 5
        """, (student_id,))
        recent_applications = cursor.fetchall()

        # 6. Recent Skills Added
        cursor.execute("""
            SELECT sk.name, sk.category, ss.proficiency, ss.created_at
            FROM student_skills ss
            JOIN skills sk ON ss.skill_id = sk.id
            WHERE ss.student_id = %s
            ORDER BY ss.created_at DESC
            LIMIT 5
        """, (student_id,))
        recent_skills = cursor.fetchall()

        # 7. Recent Aptitude Test Results
        cursor.execute("""
            SELECT category, total_questions, correct_answers, score_percentage, completed_at
            FROM aptitude_results
            WHERE student_id = %s
            ORDER BY completed_at DESC
            LIMIT 4
        """, (student_id,))
        recent_tests = cursor.fetchall()

        # 8. Resume Record
        cursor.execute("SELECT completion_percentage, updated_at FROM resumes WHERE student_id = %s", (student_id,))
        resume_record = cursor.fetchone()
        resume_completion = resume_record['completion_percentage'] if resume_record else 0

    return render_template(
        'dashboard/dashboard.html',
        student=student,
        readiness=readiness,
        skills_summary=skills_summary,
        app_summary=app_summary,
        recent_applications=recent_applications,
        recent_skills=recent_skills,
        recent_tests=recent_tests,
        resume_completion=resume_completion
    )
