from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from modules.auth import student_required
from database.db import get_db
from services.readiness_service import ReadinessService

skills_bp = Blueprint('skills', __name__)

@skills_bp.route('/skills', methods=['GET'])
@student_required
def view_skills():
    """List student's skills, available skills, and missing recommendations."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        # 1. Fetch student's added skills
        cursor.execute("""
            SELECT ss.id AS student_skill_id, ss.proficiency, ss.years_of_experience, ss.created_at,
                   sk.id AS skill_id, sk.name, sk.category, sk.description
            FROM student_skills ss
            JOIN skills sk ON ss.skill_id = sk.id
            WHERE ss.student_id = %s
            ORDER BY sk.category DESC, sk.name ASC
        """, (student_id,))
        student_skills = cursor.fetchall()

        # 2. Fetch all system catalog skills
        cursor.execute("SELECT * FROM skills ORDER BY category, name ASC")
        all_skills = cursor.fetchall()

        # 3. Identify missing skills (popular industry skills student hasn't added yet)
        added_skill_ids = [s['skill_id'] for s in student_skills]
        if added_skill_ids:
            format_strings = ','.join(['%s'] * len(added_skill_ids))
            cursor.execute(f"""
                SELECT * FROM skills 
                WHERE id NOT IN ({format_strings})
                ORDER BY category, name ASC
            """, tuple(added_skill_ids))
            missing_skills = cursor.fetchall()
        else:
            missing_skills = all_skills

    # Partition skills
    tech_skills = [s for s in student_skills if s['category'] == 'technical']
    soft_skills = [s for s in student_skills if s['category'] == 'soft']

    return render_template(
        'skills/skills.html',
        student_skills=student_skills,
        tech_skills=tech_skills,
        soft_skills=soft_skills,
        all_skills=all_skills,
        missing_skills=missing_skills
    )

@skills_bp.route('/skills/add', methods=['POST'])
@student_required
def add_skill():
    """Add a skill to the student profile."""
    student_id = session['student_id']
    skill_id = request.form.get('skill_id')
    custom_name = request.form.get('custom_name', '').strip()
    category = request.form.get('category', 'technical')
    proficiency = request.form.get('proficiency', 'Beginner')
    years_exp = request.form.get('years_of_experience', 0)

    try:
        years_exp = int(years_exp)
    except ValueError:
        years_exp = 0

    if proficiency not in ['Beginner', 'Intermediate', 'Advanced']:
        proficiency = 'Beginner'

    with get_db() as (cursor, conn):
        target_skill_id = None

        if skill_id and skill_id.isdigit():
            target_skill_id = int(skill_id)
        elif custom_name:
            # Check or create custom skill in skills table
            cursor.execute("SELECT id FROM skills WHERE LOWER(name) = LOWER(%s)", (custom_name,))
            existing = cursor.fetchone()
            if existing:
                target_skill_id = existing['id']
            else:
                cursor.execute(
                    "INSERT INTO skills (name, category, description) VALUES (%s, %s, %s)",
                    (custom_name, category, f"Custom skill added by user")
                )
                target_skill_id = cursor.lastrowid
        else:
            flash('Please select an existing skill or enter a new skill name.', 'danger')
            return redirect(url_for('skills.view_skills'))

        # Check if already added
        cursor.execute(
            "SELECT id FROM student_skills WHERE student_id = %s AND skill_id = %s",
            (student_id, target_skill_id)
        )
        if cursor.fetchone():
            flash('You have already added this skill to your profile.', 'warning')
            return redirect(url_for('skills.view_skills'))

        # Insert student skill
        cursor.execute("""
            INSERT INTO student_skills (student_id, skill_id, proficiency, years_of_experience)
            VALUES (%s, %s, %s, %s)
        """, (student_id, target_skill_id, proficiency, years_exp))

    # Recalculate readiness
    ReadinessService.calculate_readiness(student_id)

    flash('Skill added to your profile successfully!', 'success')
    return redirect(url_for('skills.view_skills'))

@skills_bp.route('/skills/<int:student_skill_id>/edit', methods=['POST'])
@student_required
def edit_skill(student_skill_id):
    """Update proficiency of an existing student skill."""
    student_id = session['student_id']
    proficiency = request.form.get('proficiency', 'Beginner')
    years_exp = request.form.get('years_of_experience', 0)

    try:
        years_exp = int(years_exp)
    except ValueError:
        years_exp = 0

    if proficiency not in ['Beginner', 'Intermediate', 'Advanced']:
        proficiency = 'Beginner'

    with get_db() as (cursor, conn):
        cursor.execute("""
            UPDATE student_skills 
            SET proficiency = %s, years_of_experience = %s
            WHERE id = %s AND student_id = %s
        """, (proficiency, years_exp, student_skill_id, student_id))

    # Recalculate readiness
    ReadinessService.calculate_readiness(student_id)

    flash('Skill proficiency updated.', 'success')
    return redirect(url_for('skills.view_skills'))

@skills_bp.route('/skills/<int:student_skill_id>/delete', methods=['POST'])
@student_required
def delete_skill(student_skill_id):
    """Remove a skill from the student profile."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("DELETE FROM student_skills WHERE id = %s AND student_id = %s", (student_skill_id, student_id))

    # Recalculate readiness
    ReadinessService.calculate_readiness(student_id)

    flash('Skill removed from your profile.', 'info')
    return redirect(url_for('skills.view_skills'))
