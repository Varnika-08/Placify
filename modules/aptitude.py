from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from modules.auth import student_required
from database.db import get_db
from services.readiness_service import ReadinessService
from services.notification_service import NotificationService

aptitude_bp = Blueprint('aptitude', __name__)

@aptitude_bp.route('/aptitude', methods=['GET'])
@student_required
def aptitude_home():
    """Aptitude test dashboard showing categories, question counts, and historical performance."""
    student_id = session['student_id']

    with get_db() as (cursor, conn):
        # Category statistics
        cursor.execute("""
            SELECT category, COUNT(*) as count 
            FROM aptitude_questions 
            GROUP BY category
        """)
        categories_data = {row['category']: row['count'] for row in cursor.fetchall()}

        # Student's past test results
        cursor.execute("""
            SELECT * FROM aptitude_results 
            WHERE student_id = %s 
            ORDER BY completed_at DESC
        """, (student_id,))
        results_history = cursor.fetchall()

        # Average performance
        cursor.execute("""
            SELECT AVG(score_percentage) as avg_score, COUNT(*) as total_taken
            FROM aptitude_results
            WHERE student_id = %s
        """, (student_id,))
        summary = cursor.fetchone()

    categories = [
        {
            'name': 'Quantitative Aptitude',
            'desc': 'Time & Work, Percentages, Profit & Loss, Speed, Probability',
            'count': categories_data.get('Quantitative Aptitude', 0),
            'icon': 'bi-calculator'
        },
        {
            'name': 'Logical Reasoning',
            'desc': 'Number Series, Blood Relations, Syllogisms, Coding & Seating',
            'count': categories_data.get('Logical Reasoning', 0),
            'icon': 'bi-diagram-3'
        },
        {
            'name': 'Verbal Ability',
            'desc': 'Sentence Correction, Synonyms & Antonyms, Comprehension, Idioms',
            'count': categories_data.get('Verbal Ability', 0),
            'icon': 'bi-chat-quote'
        }
    ]

    return render_template(
        'aptitude/aptitude_home.html',
        categories=categories,
        results_history=results_history,
        summary=summary
    )

@aptitude_bp.route('/aptitude/test/<category>', methods=['GET'])
@student_required
def start_test(category):
    """Start an interactive aptitude assessment without exposing correct answers."""
    with get_db() as (cursor, conn):
        # Fetch questions excluding correct_option and explanation
        cursor.execute("""
            SELECT id, category, question_text, option_a, option_b, option_c, option_d, difficulty
            FROM aptitude_questions
            WHERE category = %s
            ORDER BY RAND()
            LIMIT 10
        """, (category,))
        questions = cursor.fetchall()

    if not questions:
        flash(f"No questions found for {category}.", 'warning')
        return redirect(url_for('aptitude.aptitude_home'))

    # Store question IDs in session to validate submission
    session['current_test_q_ids'] = [q['id'] for q in questions]
    session['current_test_category'] = category

    # Duration: 10 minutes (600 seconds)
    duration_seconds = len(questions) * 60

    return render_template(
        'aptitude/test.html',
        category=category,
        questions=questions,
        duration_seconds=duration_seconds,
        total_questions=len(questions)
    )

@aptitude_bp.route('/aptitude/submit', methods=['POST'])
@student_required
def submit_test():
    """Score the submitted aptitude test, store result in MariaDB, and show answers."""
    student_id = session['student_id']
    category = session.get('current_test_category', 'Quantitative Aptitude')
    question_ids = session.get('current_test_q_ids', [])
    time_taken = request.form.get('time_taken', 0)

    try:
        time_taken_seconds = int(time_taken)
    except ValueError:
        time_taken_seconds = 0

    if not question_ids:
        flash('Test session invalid or expired. Please retake the test.', 'danger')
        return redirect(url_for('aptitude.aptitude_home'))

    # Fetch correct answers and explanations
    format_strings = ','.join(['%s'] * len(question_ids))
    with get_db() as (cursor, conn):
        cursor.execute(f"""
            SELECT id, question_text, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty
            FROM aptitude_questions
            WHERE id IN ({format_strings})
        """, tuple(question_ids))
        questions = cursor.fetchall()

    q_dict = {q['id']: q for q in questions}

    correct_count = 0
    total_q = len(question_ids)
    breakdown = []

    for qid in question_ids:
        q = q_dict.get(qid)
        if not q:
            continue

        student_answer = request.form.get(f'q_{qid}', '').strip().upper()
        is_correct = (student_answer == q['correct_option'])
        if is_correct:
            correct_count += 1

        breakdown.append({
            'question_text': q['question_text'],
            'option_a': q['option_a'],
            'option_b': q['option_b'],
            'option_c': q['option_c'],
            'option_d': q['option_d'],
            'correct_option': q['correct_option'],
            'student_answer': student_answer or 'Unanswered',
            'is_correct': is_correct,
            'explanation': q['explanation'],
            'difficulty': q['difficulty']
        })

    score_percentage = round((correct_count / total_q) * 100.0, 2) if total_q > 0 else 0.0

    # Save test result in MariaDB
    with get_db() as (cursor, conn):
        cursor.execute("""
            INSERT INTO aptitude_results 
            (student_id, category, total_questions, correct_answers, score_percentage, time_taken_seconds)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (student_id, category, total_q, correct_count, score_percentage, time_taken_seconds))
        result_id = cursor.lastrowid

    # In-app notification
    NotificationService.create_notification(
        student_id=student_id,
        title=f"Aptitude Test Completed: {category}",
        message=f"You scored {correct_count}/{total_q} ({score_percentage}%) in {category}.",
        notif_type="success" if score_percentage >= 60 else "info"
    )

    # Recalculate placement readiness
    ReadinessService.calculate_readiness(student_id)

    # Clear active test session variables
    session.pop('current_test_q_ids', None)
    session.pop('current_test_category', None)

    return render_template(
        'aptitude/results.html',
        category=category,
        total_q=total_q,
        correct_count=correct_count,
        score_percentage=score_percentage,
        time_taken_seconds=time_taken_seconds,
        breakdown=breakdown
    )
