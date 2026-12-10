import unittest
import sys
from pathlib import Path
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app
from database.db import get_db
from services.readiness_service import ReadinessService
from csrf_test_client import CsrfTestClient

class TestReadinessIndex(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.test_client_class = CsrfTestClient
        self.client = self.app.test_client()

        # Create test student
        self.test_email = 'readiness_tester@placify.edu'
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE email = %s", (self.test_email,))
            cursor.execute("""
                INSERT INTO students (full_name, email, phone, college, department, graduation_year, password_hash, is_verified)
                VALUES ('Readiness Tester', %s, '9876543210', 'Apex College', 'CSE', 2026, %s, TRUE)
            """, (self.test_email, generate_password_hash('Password@123')))
            self.student_id = cursor.lastrowid

    def tearDown(self):
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE id = %s", (self.student_id,))

    def test_dynamic_readiness_calculation(self):
        """Test that adding skills, taking tests, and practicing HR updates readiness index dynamically."""
        # Baseline score with empty profile
        initial = ReadinessService.calculate_readiness(self.student_id)
        self.assertIsInstance(initial['overall_score'], float)

        # 1. Add Technical Skills
        with get_db() as (cursor, conn):
            cursor.execute("SELECT id FROM skills WHERE category = 'technical' LIMIT 3")
            skill_ids = [r['id'] for r in cursor.fetchall()]
            for sid in skill_ids:
                cursor.execute("""
                    INSERT INTO student_skills (student_id, skill_id, proficiency)
                    VALUES (%s, %s, 'Advanced')
                """, (self.student_id, sid))

        # 2. Add Aptitude Result
        with get_db() as (cursor, conn):
            cursor.execute("""
                INSERT INTO aptitude_results (student_id, category, total_questions, correct_answers, score_percentage)
                VALUES (%s, 'Quantitative Aptitude', 10, 8, 80.0)
            """, (self.student_id,))

        # 3. Add HR Practice
        with get_db() as (cursor, conn):
            cursor.execute("SELECT id FROM hr_questions LIMIT 2")
            hr_ids = [r['id'] for r in cursor.fetchall()]
            for hrid in hr_ids:
                cursor.execute("""
                    INSERT INTO hr_practice (student_id, hr_question_id, is_practiced)
                    VALUES (%s, %s, TRUE)
                """, (self.student_id, hrid))

        # Recalculate
        updated = ReadinessService.calculate_readiness(self.student_id)

        # Verify score has dynamically increased
        self.assertGreater(updated['overall_score'], initial['overall_score'])
        self.assertGreater(updated['technical_score'], 0.0)
        self.assertGreater(updated['aptitude_score'], 0.0)
        self.assertGreater(updated['hr_score'], 0.0)

        # Verify record was persisted in MariaDB readiness_scores
        with get_db() as (cursor, conn):
            cursor.execute("SELECT * FROM readiness_scores WHERE student_id = %s", (self.student_id,))
            rec = cursor.fetchone()
            self.assertIsNotNone(rec)
            self.assertEqual(float(rec['overall_score']), updated['overall_score'])

if __name__ == '__main__':
    unittest.main()
