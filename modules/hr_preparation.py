from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from modules.auth import student_required
from database.db import get_db
from services.readiness_service import ReadinessService

hr_bp = Blueprint('hr', __name__)

@hr_bp.route('/hr-preparation', methods=['GET'])
@student_required
def questions_list():
    """List all HR interview questions with student's practice status."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("""
            SELECT q.*, 
                   hp.is_practiced, 
                   hp.student_notes, 
                   hp.practiced_at
            FROM hr_questions q
            LEFT JOIN hr_practice hp ON q.id = hp.hr_question_id AND hp.student_id = %s
            ORDER BY q.id ASC
        """, (student_id,))
        questions = cursor.fetchall()

    total_q = len(questions)
    completed_q = sum(1 for q in questions if q['is_practiced'])
    progress_pct = round((completed_q / total_q) * 100.0, 1) if total_q > 0 else 0.0

    return render_template(
        'hr/questions.html',
        questions=questions,
        total_q=total_q,
        completed_q=completed_q,
        progress_pct=progress_pct
    )

@hr_bp.route('/hr-preparation/practice/<int:question_id>', methods=['GET', 'POST'])
@student_required
def practice_question(question_id):
    """View detailed answering tips, sample answer, and record personal practice response."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("SELECT * FROM hr_questions WHERE id = %s", (question_id,))
        question = cursor.fetchone()

        if not question:
            flash('Interview question not found.', 'danger')
            return redirect(url_for('hr.questions_list'))

        # Fetch student practice record
        cursor.execute("""
            SELECT * FROM hr_practice 
            WHERE student_id = %s AND hr_question_id = %s
        """, (student_id, question_id))
        practice_record = cursor.fetchone()

    if request.method == 'POST':
        student_notes = request.form.get('student_notes', '').strip()
        mark_completed = request.form.get('mark_completed') == '1'

        with get_db() as (cursor, conn):
            cursor.execute("""
                INSERT INTO hr_practice (student_id, hr_question_id, student_notes, is_practiced)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    student_notes = VALUES(student_notes),
                    is_practiced = VALUES(is_practiced),
                    practiced_at = CURRENT_TIMESTAMP
            """, (student_id, question_id, student_notes, mark_completed))

        # Recalculate placement readiness
        ReadinessService.calculate_readiness(student_id)

        flash('Practice response saved successfully!', 'success')
        return redirect(url_for('hr.questions_list'))

    return render_template(
        'hr/practice.html',
        question=question,
        practice_record=practice_record
    )

@hr_bp.route('/hr-preparation/toggle-status/<int:question_id>', methods=['POST'])
@student_required
def toggle_practice_status(question_id):
    """Quick toggle to mark question as practiced or unpracticed."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        cursor.execute("""
            SELECT is_practiced FROM hr_practice 
            WHERE student_id = %s AND hr_question_id = %s
        """, (student_id, question_id))
        row = cursor.fetchone()

        new_status = not row['is_practiced'] if row else True

        cursor.execute("""
            INSERT INTO hr_practice (student_id, hr_question_id, is_practiced)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE is_practiced = VALUES(is_practiced)
        """, (student_id, question_id, new_status))

    # Recalculate readiness
    ReadinessService.calculate_readiness(student_id)

    status_msg = "marked as practiced" if new_status else "marked as uncompleted"
    flash(f"Question {status_msg}.", 'info')
    return redirect(url_for('hr.questions_list'))
