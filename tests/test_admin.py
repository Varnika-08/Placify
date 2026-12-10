import unittest
import sys
from pathlib import Path
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app
from database.db import get_db
from services.otp_service import OTPService
from csrf_test_client import CsrfTestClient

class TestAdminModule(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SIMULATE_EMAIL'] = True
        self.app.test_client_class = CsrfTestClient
        self.client = self.app.test_client()

        # Create test admin
        self.admin_user = 'test_admin_runner'
        self.admin_email = 'test_admin_runner@placify.edu'
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM admins WHERE username = %s", (self.admin_user,))
            cursor.execute("""
                INSERT INTO admins (username, email, password_hash, full_name, role)
                VALUES (%s, %s, %s, 'Unit Test Admin', 'admin')
            """, (self.admin_user, self.admin_email, generate_password_hash('AdminPass@123')))
            self.admin_id = cursor.lastrowid

            # Create test student & application for review testing
            cursor.execute("""
                INSERT INTO students (full_name, email, phone, college, department, graduation_year, password_hash, is_verified)
                VALUES ('Review Candidate', 'review_cand@placify.edu', '9123456789', 'Tech College', 'ISE', 2026, 'hash', TRUE)
            """)
            self.student_id = cursor.lastrowid

            cursor.execute("SELECT id FROM internships LIMIT 1")
            internship_id = cursor.fetchone()['id']

            cursor.execute("""
                INSERT INTO applications (student_id, internship_id, status)
                VALUES (%s, %s, 'Pending')
            """, (self.student_id, internship_id))
            self.application_id = cursor.lastrowid

    def tearDown(self):
        OTPService.clear_demo_otp(self.admin_email, 'admin_login')
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM applications WHERE id = %s", (self.application_id,))
            cursor.execute("DELETE FROM students WHERE id = %s", (self.student_id,))
            cursor.execute(
                "DELETE FROM email_verification WHERE email = %s AND verification_type = 'admin_login'",
                (self.admin_email,)
            )
            cursor.execute("DELETE FROM admins WHERE id = %s", (self.admin_id,))

    def test_admin_login_success(self):
        """Verify an admin needs both a password and an OTP to sign in."""
        login_resp = self.client.post('/admin/login', data={
            'username': self.admin_user,
            'password': 'AdminPass@123'
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b'Admin Demo OTP', login_resp.data)

        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get('pending_admin_id'), self.admin_id)
            self.assertNotIn('admin_id', sess)

        otp = OTPService.get_demo_otp(self.admin_email, 'admin_login')
        self.assertIsNotNone(otp)
        verify_resp = self.client.post('/admin/verify-otp', data={
            'otp': otp
        }, follow_redirects=True)
        self.assertEqual(verify_resp.status_code, 200)
        self.assertIn(b'Placement Control Center', verify_resp.data)

    def test_admin_is_not_authenticated_before_otp(self):
        self.client.post('/admin/login', data={
            'username': self.admin_user,
            'password': 'AdminPass@123'
        })
        response = self.client.post('/admin/verify-otp', data={'otp': '000000'})
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as sess:
            self.assertNotIn('admin_id', sess)
            self.assertIn('pending_admin_id', sess)

    def test_admin_demo_otp_is_hidden_outside_simulation_mode(self):
        self.client.post('/admin/login', data={
            'username': self.admin_user,
            'password': 'AdminPass@123'
        })
        otp = OTPService.get_demo_otp(self.admin_email, 'admin_login')
        self.assertIsNotNone(otp)
        self.app.config['SIMULATE_EMAIL'] = False

        response = self.client.get('/admin/verify-otp')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'Admin Demo OTP', response.data)
        self.assertNotIn(otp.encode(), response.data)

    def test_student_cannot_access_admin_portal(self):
        """Test role isolation: students cannot access admin dashboard."""
        with self.client.session_transaction() as sess:
            sess['student_id'] = self.student_id
            sess['role'] = 'student'

        resp = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertIn(b'Administrator authentication required', resp.data)

    def test_admin_accept_application_and_review_history(self):
        """Test administrative ACCEPT action updates DB and logs review audit."""
        # Authenticate admin
        with self.client.session_transaction() as sess:
            sess['admin_id'] = self.admin_id
            sess['admin_username'] = self.admin_user
            sess['admin_name'] = 'Unit Test Admin'
            sess['role'] = 'admin'

        # Review application: ACCEPT
        resp = self.client.post(f'/admin/applications/{self.application_id}/review', data={
            'status': 'Accepted',
            'remarks': 'Candidate has outstanding technical credentials.'
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

        # Verify application status updated in MariaDB
        with get_db() as (cursor, conn):
            cursor.execute("SELECT status FROM applications WHERE id = %s", (self.application_id,))
            app_rec = cursor.fetchone()
            self.assertEqual(app_rec['status'], 'Accepted')

            # Verify audit record in application_reviews
            cursor.execute("SELECT * FROM application_reviews WHERE application_id = %s", (self.application_id,))
            audit = cursor.fetchone()
            self.assertIsNotNone(audit)
            self.assertEqual(audit['new_status'], 'Accepted')
            self.assertEqual(audit['admin_id'], self.admin_id)
            self.assertIn('outstanding technical', audit['remarks'])

if __name__ == '__main__':
    unittest.main()
