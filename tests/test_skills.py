import unittest
import sys
from pathlib import Path
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app
from database.db import get_db
from csrf_test_client import CsrfTestClient

class TestSkillsCRUD(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.test_client_class = CsrfTestClient
        self.client = self.app.test_client()

        # Create a test student in DB
        self.test_email = 'skills_test_student@placify.edu'
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE email = %s", (self.test_email,))
            cursor.execute("""
                INSERT INTO students (full_name, email, phone, college, department, graduation_year, password_hash, is_verified)
                VALUES ('Skills Tester', %s, '9876543210', 'College of Eng', 'CSE', 2026, %s, TRUE)
            """, (self.test_email, generate_password_hash('Password@123')))
            self.student_id = cursor.lastrowid

        # Log student in via session
        with self.client.session_transaction() as sess:
            sess['student_id'] = self.student_id
            sess['student_name'] = 'Skills Tester'
            sess['student_email'] = self.test_email
            sess['role'] = 'student'

    def tearDown(self):
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE id = %s", (self.student_id,))

    def test_add_and_edit_and_delete_skill(self):
        """Test full CRUD lifecycle for student skills."""
        # 1. Add skill from catalog (e.g. Python)
        with get_db() as (cursor, conn):
            cursor.execute("SELECT id FROM skills WHERE name = 'Python' LIMIT 1")
            py_skill = cursor.fetchone()
            py_skill_id = py_skill['id'] if py_skill else 1

        add_resp = self.client.post('/skills/add', data={
            'skill_id': py_skill_id,
            'proficiency': 'Beginner',
            'years_of_experience': '1'
        }, follow_redirects=True)
        self.assertEqual(add_resp.status_code, 200)

        # Check in DB
        with get_db() as (cursor, conn):
            cursor.execute("SELECT * FROM student_skills WHERE student_id = %s AND skill_id = %s", (self.student_id, py_skill_id))
            rec = cursor.fetchone()
            self.assertIsNotNone(rec)
            self.assertEqual(rec['proficiency'], 'Beginner')
            student_skill_id = rec['id']

        # 2. Edit proficiency to Advanced
        edit_resp = self.client.post(f'/skills/{student_skill_id}/edit', data={
            'proficiency': 'Advanced',
            'years_of_experience': '3'
        }, follow_redirects=True)
        self.assertEqual(edit_resp.status_code, 200)

        with get_db() as (cursor, conn):
            cursor.execute("SELECT proficiency FROM student_skills WHERE id = %s", (student_skill_id,))
            updated = cursor.fetchone()
            self.assertEqual(updated['proficiency'], 'Advanced')

        # 3. Delete skill
        del_resp = self.client.post(f'/skills/{student_skill_id}/delete', follow_redirects=True)
        self.assertEqual(del_resp.status_code, 200)

        with get_db() as (cursor, conn):
            cursor.execute("SELECT * FROM student_skills WHERE id = %s", (student_skill_id,))
            self.assertIsNone(cursor.fetchone())

if __name__ == '__main__':
    unittest.main()
