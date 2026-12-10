from flask import Blueprint, render_template, session
from modules.auth import student_required
from services.readiness_service import ReadinessService

readiness_bp = Blueprint('readiness', __name__)

@readiness_bp.route('/readiness', methods=['GET'])
@student_required
def placement_readiness():
    """Detailed Placement Readiness Index dashboard with dynamic metrics and analytics."""
    student_id = session['student_id']
    readiness = ReadinessService.calculate_readiness(student_id)
    return render_template('readiness/readiness.html', readiness=readiness)
