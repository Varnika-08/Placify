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

class TestInternshipsModule(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SIMULATE_EMAIL'] = True
        self.app.test_client_class = CsrfTestClient
        self.client = self.app.test_client()

        # Create test student & internship
        self.test_email = 'intern_applicant@placify.edu'
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE email = %s", (self.test_email,))
            cursor.execute("""
                INSERT INTO students (full_name, email, phone, college, department, graduation_year, password_hash, is_verified)
                VALUES ('Intern Applicant', %s, '9876543210', 'Apex Engineering', 'ECE', 2026, %s, TRUE)
            """, (self.test_email, generate_password_hash('Password@123')))
            self.student_id = cursor.lastrowid

            cursor.execute("SELECT id FROM internships WHERE status = 'Open' LIMIT 1")
            row = cursor.fetchone()
            self.internship_id = row['id']

        with self.client.session_transaction() as sess:
            sess['student_id'] = self.student_id
            sess['student_name'] = 'Intern Applicant'
            sess['student_email'] = self.test_email
            sess['role'] = 'student'

    def tearDown(self):
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM applications WHERE student_id = %s", (self.student_id,))
            cursor.execute("DELETE FROM students WHERE id = %s", (self.student_id,))

    def test_apply_internship_and_duplicate_prevention(self):
        """Test submitting application and preventing duplicate submissions."""
        # 1. Apply
        apply_resp = self.client.post(f'/internships/{self.internship_id}/apply', data={
            'cover_letter': 'Excited to contribute to your engineering team!'
        }, follow_redirects=True)
        self.assertEqual(apply_resp.status_code, 200)

        # Check DB record
        with get_db() as (cursor, conn):
            cursor.execute("""
                SELECT * FROM applications 
                WHERE student_id = %s AND internship_id = %s
            """, (self.student_id, self.internship_id))
            app_record = cursor.fetchone()
            self.assertIsNotNone(app_record)
            self.assertEqual(app_record['status'], 'Pending')

        # 2. Try applying second time for same internship
        dup_resp = self.client.post(f'/internships/{self.internship_id}/apply', data={
            'cover_letter': 'Trying to re-apply'
        }, follow_redirects=True)
        self.assertIn(b'already applied', dup_resp.data)

if __name__ == '__main__':
    unittest.main()
