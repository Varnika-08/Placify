from database.db import get_db

class ReadinessService:
    @classmethod
    def calculate_readiness(cls, student_id: int) -> dict:
        """
        Calculates student placement readiness based strictly on real database records:
        - Technical Skills: 30%
        - Aptitude Performance: 30%
        - HR Preparation: 20%
        - Resume Completion: 10%
        - Internship Engagement: 10%
        Total = 100%
        """
        with get_db() as (cursor, conn):
            # 1. Technical Skills Score (Max 30)
            cursor.execute("""
                SELECT ss.proficiency, sk.name 
                FROM student_skills ss
                JOIN skills sk ON ss.skill_id = sk.id
                WHERE ss.student_id = %s AND sk.category = 'technical'
            """, (student_id,))
            tech_rows = cursor.fetchall()
            
            # Points: Beginner=1, Intermediate=2, Advanced=3. Target = 10 points.
            points_map = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3}
            tech_points = sum(points_map.get(r['proficiency'], 1) for r in tech_rows)
            tech_percentage = min(100.0, (tech_points / 10.0) * 100.0)
            tech_score = round((tech_percentage / 100.0) * 30.0, 2)

            # 2. Aptitude Performance Score (Max 30)
            cursor.execute("""
                SELECT AVG(score_percentage) AS avg_score, COUNT(*) AS test_count
                FROM aptitude_results
                WHERE student_id = %s
            """, (student_id,))
            apt_row = cursor.fetchone()
            if apt_row and apt_row['test_count'] and apt_row['test_count'] > 0:
                apt_avg = float(apt_row['avg_score'] or 0.0)
                apt_percentage = min(100.0, apt_avg)
                apt_score = round((apt_percentage / 100.0) * 30.0, 2)
                test_count = apt_row['test_count']
            else:
                apt_avg = 0.0
                apt_percentage = 0.0
                apt_score = 0.0
                test_count = 0

            # 3. HR Preparation Score (Max 20)
            cursor.execute("SELECT COUNT(*) AS total_q FROM hr_questions")
            total_hr_q = cursor.fetchone()['total_q'] or 1

            cursor.execute("""
                SELECT COUNT(*) AS practiced_q
                FROM hr_practice
                WHERE student_id = %s AND is_practiced = TRUE
            """, (student_id,))
            practiced_hr_q = cursor.fetchone()['practiced_q'] or 0

            hr_percentage = min(100.0, (practiced_hr_q / total_hr_q) * 100.0)
            hr_score = round((hr_percentage / 100.0) * 20.0, 2)

            # 4. Resume Completion Score (Max 10)
            cursor.execute("SELECT completion_percentage FROM resumes WHERE student_id = %s", (student_id,))
            res_row = cursor.fetchone()
            resume_pct = float(res_row['completion_percentage']) if res_row else 0.0
            resume_score = round((resume_pct / 100.0) * 10.0, 2)

            # 5. Internship Engagement Score (Max 10)
            cursor.execute("SELECT COUNT(*) AS app_count FROM applications WHERE student_id = %s", (student_id,))
            app_count = cursor.fetchone()['app_count'] or 0
            if app_count >= 3:
                internship_score = 10.0
                internship_pct = 100.0
            elif app_count == 2:
                internship_score = 7.0
                internship_pct = 70.0
            elif app_count == 1:
                internship_score = 4.0
                internship_pct = 40.0
            else:
                internship_score = 0.0
                internship_pct = 0.0

            # Overall Score (Max 100)
            overall_score = round(tech_score + apt_score + hr_score + resume_score + internship_score, 1)

            # Analysis: Strengths, Weaknesses, Recommendations
            strengths = []
            weaknesses = []
            recommendations = []

            # Technical feedback
            if tech_score >= 21.0:
                strengths.append(f"Strong technical skill profile with {len(tech_rows)} skills added.")
            else:
                weaknesses.append("Technical skill inventory is below benchmark.")
                recommendations.append("Add at least 4-5 relevant technical skills and elevate your proficiencies to Intermediate/Advanced.")

            # Aptitude feedback
            if test_count > 0 and apt_score >= 21.0:
                strengths.append(f"Consistent aptitude screening readiness ({round(apt_avg, 1)}% average across {test_count} tests).")
            elif test_count > 0:
                weaknesses.append(f"Aptitude accuracy average ({round(apt_avg, 1)}%) needs improvement.")
                recommendations.append("Practice Quantitative Aptitude and Logical Reasoning mock tests to increase problem-solving speed.")
            else:
                weaknesses.append("No aptitude tests completed yet.")
                recommendations.append("Take at least 2 aptitude tests to calibrate your quantitative and verbal problem solving.")

            # HR feedback
            if hr_score >= 14.0:
                strengths.append(f"Well-practiced behavioral interview responses ({practiced_hr_q}/{total_hr_q} questions prepared).")
            else:
                weaknesses.append(f"HR behavioral responses incomplete ({practiced_hr_q}/{total_hr_q} practiced).")
                recommendations.append("Draft and rehearse STAR framework answers for situational and team-conflict HR questions.")

            # Resume feedback
            if resume_score >= 7.5:
                strengths.append(f"Comprehensive resume completion ({int(resume_pct)}%).")
            else:
                weaknesses.append(f"Resume completion is low ({int(resume_pct)}%).")
                recommendations.append("Fill in projects, education, and career objective to generate your downloadable placement resume.")

            # Internship feedback
            if internship_score >= 7.0:
                strengths.append(f"Active internship pipeline with {app_count} applications submitted.")
            else:
                weaknesses.append("Low application activity on the internship portal.")
                recommendations.append("Review open internship listings and apply to roles matching your department and skill profile.")

            strengths_text = "\n".join(strengths) if strengths else "Profile initialized. Complete module milestones to unlock strengths."
            weaknesses_text = "\n".join(weaknesses) if weaknesses else "Great foundation! Keep refining your skills and practice."
            recommendations_text = "\n".join(recommendations) if recommendations else "Maintain your momentum and continue applying for upcoming campus drives."

            # Save / Update in MariaDB readiness_scores
            cursor.execute("""
                INSERT INTO readiness_scores (
                    student_id, technical_score, aptitude_score, hr_score, resume_score,
                    internship_score, overall_score, strengths, weaknesses, recommendations
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    technical_score = VALUES(technical_score),
                    aptitude_score = VALUES(aptitude_score),
                    hr_score = VALUES(hr_score),
                    resume_score = VALUES(resume_score),
                    internship_score = VALUES(internship_score),
                    overall_score = VALUES(overall_score),
                    strengths = VALUES(strengths),
                    weaknesses = VALUES(weaknesses),
                    recommendations = VALUES(recommendations),
                    calculated_at = CURRENT_TIMESTAMP
            """, (
                student_id, tech_score, apt_score, hr_score, resume_score,
                internship_score, overall_score, strengths_text, weaknesses_text, recommendations_text
            ))

            return {
                'overall_score': overall_score,
                'technical_score': tech_score,
                'technical_percentage': round(tech_percentage, 1),
                'aptitude_score': apt_score,
                'aptitude_percentage': round(apt_percentage, 1),
                'hr_score': hr_score,
                'hr_percentage': round(hr_percentage, 1),
                'resume_score': resume_score,
                'resume_percentage': round(resume_pct, 1),
                'internship_score': internship_score,
                'internship_percentage': round(internship_pct, 1),
                'strengths': strengths,
                'weaknesses': weaknesses,
                'recommendations': recommendations,
                'test_count': test_count,
                'practiced_hr_q': practiced_hr_q,
                'total_hr_q': total_hr_q,
                'app_count': app_count,
                'tech_skills_count': len(tech_rows)
            }
