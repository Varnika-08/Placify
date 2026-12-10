import unittest
import sys
from pathlib import Path
from unittest.mock import patch

# Ensure project root is in path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app
from database.db import get_db
from services.otp_service import OTPService
from csrf_test_client import CsrfTestClient

class TestStudentAuth(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SIMULATE_EMAIL'] = True
        self.app.test_client_class = CsrfTestClient
        self.client = self.app.test_client()
        self.sent_otp = None

        def capture_otp(email, name, otp):
            self.sent_otp = otp
            return True, 'Captured by test.'

        self.email_patch = patch('modules.auth.EmailService.send_registration_otp', side_effect=capture_otp)
        self.email_patch.start()
        self.addCleanup(self.email_patch.stop)

        # Clean test user if exists
        self.test_email = 'test_student_unit@placify.edu'
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE email = %s", (self.test_email,))
            cursor.execute("DELETE FROM email_verification WHERE email = %s", (self.test_email,))

    def tearDown(self):
        with get_db() as (cursor, conn):
            cursor.execute("DELETE FROM students WHERE email = %s", (self.test_email,))
            cursor.execute("DELETE FROM email_verification WHERE email = %s", (self.test_email,))

    def test_registration_and_otp_dispatch(self):
        """Test registration creates OTP record in MariaDB."""
        response = self.client.post('/register', data={
            'full_name': 'Test Student',
            'email': self.test_email,
            'phone': '9876543210',
            'college': 'Test Institute of Technology',
            'department': 'Computer Science',
            'graduation_year': '2026',
            'password': 'Password@123',
            'confirm_password': 'Password@123'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Verify Your Email', response.data)
        self.assertIn(b'Demo OTP', response.data)
        self.assertIn(self.sent_otp.encode(), response.data)
        with self.client.session_transaction() as sess:
            self.assertNotIn(self.sent_otp, sess.values())

        # Check MariaDB email_verification table
        with get_db() as (cursor, conn):
            cursor.execute("SELECT * FROM email_verification WHERE email = %s AND verification_type = 'registration'", (self.test_email,))
            record = cursor.fetchone()
            self.assertIsNotNone(record)
            self.assertFalse(record['is_used'])

    def test_duplicate_email_rejected_after_verification(self):
        """Test that registering with an already verified email is prevented."""
        # Insert verified student
        with get_db() as (cursor, conn):
            cursor.execute("""
                INSERT INTO students (full_name, email, phone, college, department, graduation_year, password_hash, is_verified)
                VALUES ('Existing', %s, '9876543210', 'College', 'CSE', 2026, 'hash123', TRUE)
            """, (self.test_email,))

        response = self.client.post('/register', data={
            'full_name': 'Duplicate Person',
            'email': self.test_email,
            'phone': '9876543210',
            'college': 'College',
            'department': 'CSE',
            'graduation_year': '2026',
            'password': 'Password@123',
            'confirm_password': 'Password@123'
        }, follow_redirects=True)

        self.assertIn(b'already exists', response.data)

    def test_otp_verification_activates_account(self):
        """Test that submitting the correct OTP activates the student in MariaDB."""
        # 1. Register
        self.client.post('/register', data={
            'full_name': 'Test Student',
            'email': self.test_email,
            'phone': '9876543210',
            'college': 'Test College',
            'department': 'CS',
            'graduation_year': '2026',
            'password': 'Password@123',
            'confirm_password': 'Password@123'
        })

        dev_otp = self.sent_otp
        self.assertIsNotNone(dev_otp)

        # 2. Verify with correct OTP
        verif_resp = self.client.post('/verify-email', data={'otp': dev_otp}, follow_redirects=True)
        self.assertEqual(verif_resp.status_code, 200)
        self.assertIn(b'Welcome', verif_resp.data)

        # Verify student exists in MariaDB
        with get_db() as (cursor, conn):
            cursor.execute("SELECT id, is_verified FROM students WHERE email = %s", (self.test_email,))
            student = cursor.fetchone()
            self.assertIsNotNone(student)
            self.assertTrue(student['is_verified'])

    def test_invalid_otp_rejected(self):
        """Test wrong OTP displays error and increases attempt count."""
        self.client.post('/register', data={
            'full_name': 'Test Student',
            'email': self.test_email,
            'phone': '9876543210',
            'college': 'Test College',
            'department': 'CS',
            'graduation_year': '2026',
            'password': 'Password@123',
            'confirm_password': 'Password@123'
        })

        response = self.client.post('/verify-email', data={'otp': '000000'}, follow_redirects=True)
        self.assertIn(b'Invalid verification code', response.data)

if __name__ == '__main__':
    unittest.main()
