import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app
from services.otp_service import OTPService


class TestCsrfProtection(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_post_without_token_is_rejected(self):
        response = self.client.post('/register', data={})
        self.assertEqual(response.status_code, 400)
        self.assertIn(b'security token', response.data)

    def test_registration_form_contains_csrf_token(self):
        response = self.client.get('/register')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'name="csrf_token"', response.data)
        self.assertIn(b'placeholder="e.g. Alex Johnson"', response.data)
        self.assertIn(b'placeholder="e.g. ABC University"', response.data)
        self.assertIn(b'placeholder="e.g. Computer Science"', response.data)

    def test_invalid_token_is_rejected(self):
        self.client.get('/register')
        response = self.client.post('/register', data={'csrf_token': 'not-the-session-token'})
        self.assertEqual(response.status_code, 400)

    def test_demo_otp_is_only_shown_in_simulation_mode(self):
        email = 'demo-otp@example.com'
        OTPService.store_demo_otp(email, 'registration', '482731')
        self.addCleanup(OTPService.clear_demo_otp, email, 'registration')
        with self.client.session_transaction() as session:
            session['pending_email'] = email

        response = self.client.get('/verify-email')
        self.assertIn(b'Demo OTP', response.data)
        self.assertIn(b'482731', response.data)
        with self.client.session_transaction() as session:
            self.assertNotIn('482731', session.values())

        self.app.config['SIMULATE_EMAIL'] = False
        response = self.client.get('/verify-email')
        self.assertNotIn(b'482731', response.data)
        self.assertNotIn(b'Demo OTP', response.data)

    def test_database_schema_initialization_is_non_destructive(self):
        schema_path = BASE_DIR / 'database' / 'schema.sql'
        schema = schema_path.read_text(encoding='utf-8')
        self.assertNotIn('DROP TABLE', schema.upper())
        self.assertIn('CREATE TABLE IF NOT EXISTS', schema.upper())


if __name__ == '__main__':
    unittest.main()
