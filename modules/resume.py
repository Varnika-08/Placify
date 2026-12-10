import json
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file, abort
from modules.auth import student_required, admin_required
from services.resume_service import ResumeService
from services.readiness_service import ReadinessService
from config import Config
from database.db import get_db

resume_bp = Blueprint('resume', __name__)

@resume_bp.route('/resume', methods=['GET'])
@student_required
def resume_builder():
    """Resume form with auto-loaded student records and live preview support."""
    student_id = session['student_id']
    resume = ResumeService.get_or_create_resume(student_id)
    return render_template('resume/resume_form.html', resume=resume)

@resume_bp.route('/resume/save', methods=['POST'])
@student_required
def save_resume():
    """Save resume fields into MariaDB and generate downloadable PDF."""
    student_id = session['student_id']

    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip()
    phone = request.form.get('phone', '').strip()
    career_objective = request.form.get('career_objective', '').strip()
    technical_skills = request.form.get('technical_skills', '').strip()
    soft_skills = request.form.get('soft_skills', '').strip()
    achievements = request.form.get('achievements', '').strip()

    # Parse Education list
    degrees = request.form.getlist('edu_degree[]')
    institutions = request.form.getlist('edu_institution[]')
    years = request.form.getlist('edu_year[]')
    scores = request.form.getlist('edu_score[]')

    edu_items = []
    for d, inst, y, s in zip(degrees, institutions, years, scores):
        if d.strip() or inst.strip():
            edu_items.append({
                'degree': d.strip(),
                'institution': inst.strip(),
                'year': y.strip(),
                'score': s.strip()
            })

    # Parse Projects list
    proj_titles = request.form.getlist('proj_title[]')
    proj_techs = request.form.getlist('proj_tech[]')
    proj_descs = request.form.getlist('proj_desc[]')
    proj_links = request.form.getlist('proj_link[]')

    proj_items = []
    for t, tech, desc, link in zip(proj_titles, proj_techs, proj_descs, proj_links):
        if t.strip():
            proj_items.append({
                'title': t.strip(),
                'tech_stack': tech.strip(),
                'description': desc.strip(),
                'link': link.strip()
            })

    # Parse Experience list
    exp_roles = request.form.getlist('exp_role[]')
    exp_companies = request.form.getlist('exp_company[]')
    exp_durations = request.form.getlist('exp_duration[]')
    exp_descs = request.form.getlist('exp_desc[]')

    exp_items = []
    for r, c, dur, d in zip(exp_roles, exp_companies, exp_durations, exp_descs):
        if r.strip() or c.strip():
            exp_items.append({
                'role': r.strip(),
                'company': c.strip(),
                'duration': dur.strip(),
                'description': d.strip()
            })

    # Parse Certifications
    cert_names = request.form.getlist('cert_name[]')
    cert_issuers = request.form.getlist('cert_issuer[]')
    cert_years = request.form.getlist('cert_year[]')

    cert_items = []
    for n, iss, y in zip(cert_names, cert_issuers, cert_years):
        if n.strip():
            cert_items.append({
                'name': n.strip(),
                'issuer': iss.strip(),
                'year': y.strip()
            })

    payload = {
        'full_name': full_name,
        'email': email,
        'phone': phone,
        'career_objective': career_objective,
        'education_json': json.dumps(edu_items),
        'technical_skills': technical_skills,
        'soft_skills': soft_skills,
        'projects_json': json.dumps(proj_items),
        'experience_json': json.dumps(exp_items),
        'certifications_json': json.dumps(cert_items),
        'achievements': achievements
    }

    success, msg, pdf_path = ResumeService.save_and_generate(student_id, payload)

    # Recalculate readiness
    ReadinessService.calculate_readiness(student_id)

    if success:
        flash('Resume details saved and PDF generated successfully!', 'success')
    else:
        flash(f"Could not generate PDF resume: {msg}", 'danger')

    return redirect(url_for('resume.resume_preview'))

@resume_bp.route('/resume/preview', methods=['GET'])
@student_required
def resume_preview():
    """Preview rendered resume and provide download button."""
    student_id = session['student_id']
    resume = ResumeService.get_or_create_resume(student_id)
    return render_template('resume/resume_preview.html', resume=resume)

@resume_bp.route('/resume/download', methods=['GET'])
@student_required
def download_resume():
    """Download the student's generated ReportLab PDF resume."""
    student_id = session['student_id']
    pdf_path = Config.RESUMES_DIR / f"resume_student_{student_id}.pdf"

    if not pdf_path.exists():
        # Generate on the fly if missing
        resume = ResumeService.get_or_create_resume(student_id)
        ResumeService.generate_pdf(student_id, resume)

    if pdf_path.exists():
        return send_file(
            str(pdf_path),
            as_attachment=True,
            download_name=f"{session.get('student_name', 'Student').replace(' ', '_')}_Resume.pdf",
            mimetype='application/pdf'
        )
    flash('Resume PDF not found. Please save your resume first.', 'warning')
    return redirect(url_for('resume.resume_builder'))

@resume_bp.route('/resume/view-pdf/<int:student_id>', methods=['GET'])
def view_student_pdf(student_id):
    """View PDF resume (allowed for the owner student or authenticated admin)."""
    is_owner = (session.get('student_id') == student_id)
    is_admin = bool(session.get('admin_id'))

    if not (is_owner or is_admin):
        abort(403)

    pdf_path = Config.RESUMES_DIR / f"resume_student_{student_id}.pdf"
    if not pdf_path.exists():
        resume = ResumeService.get_or_create_resume(student_id)
        ResumeService.generate_pdf(student_id, resume)

    if pdf_path.exists():
        return send_file(str(pdf_path), mimetype='application/pdf')
    flash('Resume PDF is currently unavailable.', 'warning')
    return redirect(url_for('dashboard.student_dashboard'))
