import json
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from config import Config
from database.db import get_db

class ResumeService:
    @staticmethod
    def calculate_completion(data: dict) -> int:
        """Calculate resume completion percentage (0 - 100%)."""
        total_points = 0
        max_points = 100

        if data.get('full_name') and data.get('email') and data.get('phone'):
            total_points += 15
        if data.get('career_objective') and len(data['career_objective'].strip()) > 20:
            total_points += 15
        
        # Education
        edu = data.get('education_json', [])
        if isinstance(edu, str):
            try:
                edu = json.loads(edu)
            except Exception:
                edu = []
        if edu and len(edu) > 0 and any(e.get('degree') or e.get('institution') for e in edu):
            total_points += 20

        # Technical skills
        if data.get('technical_skills') and len(data['technical_skills'].strip()) > 3:
            total_points += 15

        # Soft skills
        if data.get('soft_skills') and len(data['soft_skills'].strip()) > 3:
            total_points += 10

        # Projects
        proj = data.get('projects_json', [])
        if isinstance(proj, str):
            try:
                proj = json.loads(proj)
            except Exception:
                proj = []
        if proj and len(proj) > 0 and any(p.get('title') for p in proj):
            total_points += 15

        # Experience or certifications
        exp = data.get('experience_json', [])
        certs = data.get('certifications_json', [])
        ach = data.get('achievements', '')
        if (exp and len(exp) > 0) or (certs and len(certs) > 0) or (ach and len(ach.strip()) > 10):
            total_points += 10

        return min(total_points, max_points)

    @classmethod
    def generate_pdf(cls, student_id: int, resume_data: dict) -> str:
        """
        Generates a professional executive resume PDF using ReportLab.
        Returns the absolute file path to the generated PDF.
        """
        output_filename = f"resume_student_{student_id}.pdf"
        output_path = Config.RESUMES_DIR / output_filename

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        # Custom styles
        primary_color = colors.HexColor('#1e3a8a')
        secondary_color = colors.HexColor('#2563eb')
        dark_text = colors.HexColor('#0f172a')
        muted_text = colors.HexColor('#475569')

        name_style = ParagraphStyle(
            'ResumeName',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=primary_color,
            spaceAfter=4,
            alignment=0
        )
        contact_style = ParagraphStyle(
            'ResumeContact',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=13,
            textColor=muted_text,
            spaceAfter=12
        )
        section_heading = ParagraphStyle(
            'ResumeSectionHeading',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            textColor=primary_color,
            spaceBefore=10,
            spaceAfter=4
        )
        body_style = ParagraphStyle(
            'ResumeBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=13.5,
            textColor=dark_text,
            spaceAfter=4
        )
        bold_item = ParagraphStyle(
            'ResumeBoldItem',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=14,
            textColor=dark_text
        )

        elements = []

        # 1. Header (Name & Contact Details)
        full_name = resume_data.get('full_name') or 'Student Candidate'
        elements.append(Paragraph(full_name.upper(), name_style))

        contact_parts = []
        if resume_data.get('email'):
            contact_parts.append(f"Email: {resume_data['email']}")
        if resume_data.get('phone'):
            contact_parts.append(f"Phone: {resume_data['phone']}")
        if resume_data.get('linkedin'):
            contact_parts.append(f"LinkedIn: {resume_data['linkedin']}")
        if resume_data.get('github'):
            contact_parts.append(f"GitHub: {resume_data['github']}")

        contact_line = " &nbsp;|&nbsp; ".join(contact_parts)
        elements.append(Paragraph(contact_line, contact_style))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=secondary_color, spaceBefore=0, spaceAfter=8))

        # 2. Career Objective
        if resume_data.get('career_objective'):
            elements.append(Paragraph("CAREER OBJECTIVE", section_heading))
            elements.append(Paragraph(resume_data['career_objective'], body_style))
            elements.append(Spacer(1, 6))

        # 3. Education
        edu_list = resume_data.get('education_json', [])
        if isinstance(edu_list, str):
            try:
                edu_list = json.loads(edu_list)
            except Exception:
                edu_list = []
        
        if edu_list:
            elements.append(Paragraph("EDUCATION", section_heading))
            edu_table_data = []
            for item in edu_list:
                degree = item.get('degree', '')
                institution = item.get('institution', '')
                year = item.get('year', '')
                score = item.get('score', '')
                
                left_cell = f"<b>{degree}</b><br/><font color='#475569'>{institution}</font>"
                right_cell = f"<div align='right'><b>{year}</b><br/>{score}</div>"
                edu_table_data.append([
                    Paragraph(left_cell, body_style),
                    Paragraph(right_cell, body_style)
                ])

            if edu_table_data:
                edu_table = Table(edu_table_data, colWidths=[380, 160])
                edu_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 2),
                    ('LEFTPADDING', (0, 0), (-1, -1), 0),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ]))
                elements.append(edu_table)
                elements.append(Spacer(1, 4))

        # 4. Technical & Soft Skills
        tech_skills = resume_data.get('technical_skills', '')
        soft_skills = resume_data.get('soft_skills', '')
        if tech_skills or soft_skills:
            elements.append(Paragraph("SKILLS & EXPERTISE", section_heading))
            if tech_skills:
                elements.append(Paragraph(f"<b>Technical Skills:</b> {tech_skills}", body_style))
            if soft_skills:
                elements.append(Paragraph(f"<b>Soft Skills & Core Competencies:</b> {soft_skills}", body_style))
            elements.append(Spacer(1, 6))

        # 5. Projects
        proj_list = resume_data.get('projects_json', [])
        if isinstance(proj_list, str):
            try:
                proj_list = json.loads(proj_list)
            except Exception:
                proj_list = []
        
        if proj_list:
            elements.append(Paragraph("KEY PROJECTS", section_heading))
            for proj in proj_list:
                p_title = proj.get('title', 'Project')
                p_tech = proj.get('tech_stack', '')
                p_desc = proj.get('description', '')
                p_link = proj.get('link', '')

                title_line = f"<b>{p_title}</b>"
                if p_tech:
                    title_line += f" <font color='#2563eb'>| {p_tech}</font>"
                if p_link:
                    title_line += f" <font color='#64748b'>({p_link})</font>"
                elements.append(Paragraph(title_line, bold_item))
                if p_desc:
                    elements.append(Paragraph(f"• {p_desc}", body_style))
                elements.append(Spacer(1, 4))

        # 6. Experience & Internships
        exp_list = resume_data.get('experience_json', [])
        if isinstance(exp_list, str):
            try:
                exp_list = json.loads(exp_list)
            except Exception:
                exp_list = []
        
        if exp_list:
            elements.append(Paragraph("EXPERIENCE & INTERNSHIPS", section_heading))
            for exp in exp_list:
                role = exp.get('role', '')
                company = exp.get('company', '')
                duration = exp.get('duration', '')
                desc = exp.get('description', '')

                exp_table_data = [[
                    Paragraph(f"<b>{role}</b> - {company}", bold_item),
                    Paragraph(f"<div align='right'><i>{duration}</i></div>", body_style)
                ]]
                exp_table = Table(exp_table_data, colWidths=[380, 160])
                exp_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 0),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ]))
                elements.append(exp_table)
                if desc:
                    elements.append(Paragraph(f"• {desc}", body_style))
                elements.append(Spacer(1, 4))

        # 7. Certifications & Achievements
        cert_list = resume_data.get('certifications_json', [])
        if isinstance(cert_list, str):
            try:
                cert_list = json.loads(cert_list)
            except Exception:
                cert_list = []
        achievements = resume_data.get('achievements', '')

        if cert_list or achievements:
            elements.append(Paragraph("CERTIFICATIONS & ACHIEVEMENTS", section_heading))
            if cert_list:
                for c in cert_list:
                    c_name = c.get('name', '')
                    c_issuer = c.get('issuer', '')
                    c_year = c.get('year', '')
                    c_text = f"• <b>{c_name}</b>"
                    if c_issuer:
                        c_text += f" - {c_issuer}"
                    if c_year:
                        c_text += f" ({c_year})"
                    elements.append(Paragraph(c_text, body_style))
            if achievements:
                for line in achievements.strip().split('\n'):
                    if line.strip():
                        elements.append(Paragraph(f"• {line.strip()}", body_style))
            elements.append(Spacer(1, 6))

        # Build Document
        doc.build(elements)
        return str(output_path)

    @classmethod
    def get_or_create_resume(cls, student_id: int) -> dict:
        """Retrieve resume or create initial record from student profile."""
        with get_db() as (cursor, conn):
            cursor.execute("SELECT * FROM resumes WHERE student_id = %s", (student_id,))
            resume = cursor.fetchone()

            if not resume:
                # Fetch student base details
                cursor.execute("""
                    SELECT s.full_name, s.email, s.phone, s.college, s.department, s.graduation_year,
                           p.cgpa, p.linkedin_url, p.github_url
                    FROM students s
                    LEFT JOIN student_profiles p ON s.id = p.student_id
                    WHERE s.id = %s
                """, (student_id,))
                student = cursor.fetchone()

                initial_edu = []
                if student:
                    initial_edu.append({
                        "degree": f"Bachelor of Technology / B.E. in {student['department']}",
                        "institution": student['college'],
                        "year": f"Expected {student['graduation_year']}",
                        "score": f"CGPA: {student['cgpa']}" if student.get('cgpa') else ""
                    })

                # Fetch student skills
                cursor.execute("""
                    SELECT sk.name, sk.category, ss.proficiency
                    FROM student_skills ss
                    JOIN skills sk ON ss.skill_id = sk.id
                    WHERE ss.student_id = %s
                """, (student_id,))
                skills_rows = cursor.fetchall()
                tech_skills = [r['name'] for r in skills_rows if r['category'] == 'technical']
                soft_skills = [r['name'] for r in skills_rows if r['category'] == 'soft']

                data = {
                    'full_name': student['full_name'] if student else '',
                    'email': student['email'] if student else '',
                    'phone': student['phone'] if student else '',
                    'career_objective': 'Aspiring software engineer eager to apply core engineering principles and collaborative problem-solving skills to build scalable software solutions.',
                    'education_json': json.dumps(initial_edu),
                    'technical_skills': ", ".join(tech_skills),
                    'soft_skills': ", ".join(soft_skills),
                    'projects_json': json.dumps([{
                        "title": "Placement Readiness & Skill Management System",
                        "tech_stack": "Python, Flask, MariaDB, Bootstrap 5",
                        "description": "Architected a full-stack campus placement readiness portal supporting automated assessment analytics and resume generation.",
                        "link": "github.com/placify"
                    }]),
                    'certifications_json': json.dumps([]),
                    'experience_json': json.dumps([]),
                    'achievements': 'Participated in National Level Hackathon 2025\nSolved 200+ coding challenges on technical interview platforms',
                    'completion_percentage': 60
                }

                cursor.execute("""
                    INSERT INTO resumes (
                        student_id, full_name, email, phone, career_objective,
                        education_json, technical_skills, soft_skills, projects_json,
                        certifications_json, experience_json, achievements, completion_percentage
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    student_id, data['full_name'], data['email'], data['phone'],
                    data['career_objective'], data['education_json'], data['technical_skills'],
                    data['soft_skills'], data['projects_json'], data['certifications_json'],
                    data['experience_json'], data['achievements'], data['completion_percentage']
                ))

                cursor.execute("SELECT * FROM resumes WHERE student_id = %s", (student_id,))
                resume = cursor.fetchone()

            # Parse JSON fields for template convenience
            for json_field in ['education_json', 'projects_json', 'certifications_json', 'experience_json']:
                if resume.get(json_field) and isinstance(resume[json_field], str):
                    try:
                        resume[json_field + '_parsed'] = json.loads(resume[json_field])
                    except Exception:
                        resume[json_field + '_parsed'] = []
                else:
                    resume[json_field + '_parsed'] = []

            return resume

    @classmethod
    def save_and_generate(cls, student_id: int, form_data: dict) -> tuple[bool, str, str]:
        """
        Saves updated resume data, calculates completion %,
        generates the PDF, and updates the database record.
        """
        try:
            full_name = form_data.get('full_name', '').strip()
            email = form_data.get('email', '').strip()
            phone = form_data.get('phone', '').strip()
            career_objective = form_data.get('career_objective', '').strip()
            technical_skills = form_data.get('technical_skills', '').strip()
            soft_skills = form_data.get('soft_skills', '').strip()
            achievements = form_data.get('achievements', '').strip()

            # JSON encoded lists
            education_json = form_data.get('education_json', '[]')
            projects_json = form_data.get('projects_json', '[]')
            certifications_json = form_data.get('certifications_json', '[]')
            experience_json = form_data.get('experience_json', '[]')

            data_for_completion = {
                'full_name': full_name,
                'email': email,
                'phone': phone,
                'career_objective': career_objective,
                'education_json': education_json,
                'technical_skills': technical_skills,
                'soft_skills': soft_skills,
                'projects_json': projects_json,
                'certifications_json': certifications_json,
                'experience_json': experience_json,
                'achievements': achievements
            }

            completion = cls.calculate_completion(data_for_completion)

            # Generate PDF
            pdf_path = cls.generate_pdf(student_id, data_for_completion)
            rel_pdf_path = f"generated_resumes/resume_student_{student_id}.pdf"

            with get_db() as (cursor, conn):
                cursor.execute("""
                    INSERT INTO resumes (
                        student_id, full_name, email, phone, career_objective,
                        education_json, technical_skills, soft_skills, projects_json,
                        certifications_json, experience_json, achievements, file_path, completion_percentage
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        full_name = VALUES(full_name),
                        email = VALUES(email),
                        phone = VALUES(phone),
                        career_objective = VALUES(career_objective),
                        education_json = VALUES(education_json),
                        technical_skills = VALUES(technical_skills),
                        soft_skills = VALUES(soft_skills),
                        projects_json = VALUES(projects_json),
                        certifications_json = VALUES(certifications_json),
                        experience_json = VALUES(experience_json),
                        achievements = VALUES(achievements),
                        file_path = VALUES(file_path),
                        completion_percentage = VALUES(completion_percentage)
                """, (
                    student_id, full_name, email, phone, career_objective,
                    education_json, technical_skills, soft_skills, projects_json,
                    certifications_json, experience_json, achievements, rel_pdf_path, completion
                ))

            return True, "Resume updated and PDF generated successfully.", rel_pdf_path
        except Exception as e:
            return False, f"Failed to save resume: {str(e)}", ""
