import sys
import unittest
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from modules.email_service import EmailService


class TestEmailService(unittest.TestCase):
    @patch.object(EmailService, 'send_email', return_value=(True, 'sent'))
    def test_application_email_escapes_untrusted_html(self, send_email):
        EmailService.send_application_status_email(
            recipient_email='student@example.com',
            recipient_name='<script>alert(1)</script>',
            internship_title='<b>Developer</b>',
            company_name='Example & Co.',
            new_status='Accepted',
            remarks='<img src=x onerror=alert(1)>'
        )

        html = send_email.call_args.args[2]
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('&lt;b&gt;Developer&lt;/b&gt;', html)
        self.assertIn('Example &amp; Co.', html)
        self.assertNotIn('<img src=x', html)


if __name__ == '__main__':
    unittest.main()
