from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from modules.auth import student_required
from database.db import get_db
from services.readiness_service import ReadinessService

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/profile', methods=['GET', 'POST'])
@student_required
def view_profile():
    """View and update student personal and academic profile."""
    student_id = session['student_id']

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        college = request.form.get('college', '').strip()
        department = request.form.get('department', '').strip()
        graduation_year = request.form.get('graduation_year', '').strip()
        bio = request.form.get('bio', '').strip()
        cgpa = request.form.get('cgpa', '').strip()
        linkedin_url = request.form.get('linkedin_url', '').strip()
        github_url = request.form.get('github_url', '').strip()
        portfolio_url = request.form.get('portfolio_url', '').strip()
        address = request.form.get('address', '').strip()

        if not all([full_name, phone, college, department, graduation_year]):
            flash('Name, phone, college, department, and graduation year are required.', 'danger')
            return redirect(url_for('profile.view_profile'))

        try:
            grad_year_val = int(graduation_year)
            cgpa_val = float(cgpa) if cgpa else 0.0
            if cgpa_val < 0.0 or cgpa_val > 10.0:
                flash('CGPA must be between 0.0 and 10.0', 'danger')
                return redirect(url_for('profile.view_profile'))
        except ValueError:
            flash('Please enter valid numeric values for graduation year and CGPA.', 'danger')
            return redirect(url_for('profile.view_profile'))

        with get_db() as (cursor, conn):
            # Update students table
            cursor.execute("""
                UPDATE students 
                SET full_name = %s, phone = %s, college = %s, department = %s, graduation_year = %s
                WHERE id = %s
            """, (full_name, phone, college, department, grad_year_val, student_id))

            # Update or Insert student_profiles
            cursor.execute("""
                INSERT INTO student_profiles 
                (student_id, bio, cgpa, linkedin_url, github_url, portfolio_url, address)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    bio = VALUES(bio),
                    cgpa = VALUES(cgpa),
                    linkedin_url = VALUES(linkedin_url),
                    github_url = VALUES(github_url),
                    portfolio_url = VALUES(portfolio_url),
                    address = VALUES(address)
            """, (student_id, bio, cgpa_val, linkedin_url, github_url, portfolio_url, address))

            # Update session name
            session['student_name'] = full_name

        # Recalculate readiness
        ReadinessService.calculate_readiness(student_id)

        flash('Your profile has been updated successfully.', 'success')
        return redirect(url_for('profile.view_profile'))

    with get_db() as (cursor, conn):
        cursor.execute("""
            SELECT s.*, p.bio, p.cgpa, p.linkedin_url, p.github_url, p.portfolio_url, p.address
            FROM students s
            LEFT JOIN student_profiles p ON s.id = p.student_id
            WHERE s.id = %s
        """, (student_id,))
        student = cursor.fetchone()

    return render_template('profile/profile.html', student=student)
