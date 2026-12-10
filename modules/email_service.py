import smtplib
from html import escape as escape_html
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
from config import Config

logger = logging.getLogger('placify.email')
logging.basicConfig(level=logging.INFO)

class EmailService:
    @staticmethod
    def _create_html_wrapper(title: str, preheader: str, body_content: str) -> str:
        """Standard responsive branded HTML email layout."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f1f5f9; margin: 0; padding: 0; color: #1e293b; }}
    .email-container {{ max-width: 600px; margin: 30px auto; background: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05); }}
    .email-header {{ background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); color: #ffffff; padding: 30px 25px; text-align: center; }}
    .email-header h1 {{ margin: 0; font-size: 26px; font-weight: 700; letter-spacing: -0.5px; }}
    .email-header p {{ margin: 6px 0 0; font-size: 13px; color: #e2e8f0; letter-spacing: 0.5px; }}
    .email-body {{ padding: 35px 30px; font-size: 15px; line-height: 1.6; color: #334155; }}
    .otp-box {{ background: #eff6ff; border: 2px dashed #3b82f6; border-radius: 10px; padding: 18px; text-align: center; margin: 25px 0; }}
    .otp-code {{ font-size: 34px; font-weight: 800; letter-spacing: 6px; color: #1e40af; font-family: monospace; }}
    .otp-meta {{ font-size: 13px; color: #64748b; margin-top: 6px; }}
    .badge {{ display: inline-block; padding: 6px 14px; font-size: 14px; font-weight: 600; border-radius: 6px; }}
    .badge-accepted {{ background: #dcfce7; color: #166534; }}
    .badge-shortlisted {{ background: #f3e8ff; color: #6b21a8; }}
    .badge-rejected {{ background: #fee2e2; color: #991b1b; }}
    .badge-pending {{ background: #fef3c7; color: #92400e; }}
    .info-card {{ background: #f8fafc; border-left: 4px solid #3b82f6; padding: 15px 20px; border-radius: 0 8px 8px 0; margin: 20px 0; }}
    .email-footer {{ background: #f8fafc; padding: 20px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
  </style>
</head>
<body>
  <div style="display:none;font-size:1px;color:#333;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
    {preheader}
  </div>
  <div class="email-container">
    <div class="email-header">
      <h1>PLACIFY</h1>
      <p>Build Skills. Discover Opportunities. Get Placement Ready.</p>
    </div>
    <div class="email-body">
      {body_content}
    </div>
    <div class="email-footer">
      <p>&copy; 2026 Placify Platform. All rights reserved.</p>
      <p>This is an automated administrative notification. Please do not reply directly to this email.</p>
    </div>
  </div>
</body>
</html>"""

    @classmethod
    def send_email(cls, recipient_email: str, subject: str, html_content: str, text_content: str = None) -> tuple[bool, str]:
        """
        Send an email via Gmail SMTP.
        Falls back cleanly to local logging if credentials are not configured or SIMULATE_EMAIL is True.
        """
        # If simulation mode is active or credentials are empty
        has_credentials = bool(Config.MAIL_USERNAME and Config.MAIL_PASSWORD and 'your_email' not in Config.MAIL_USERNAME)
        
        if Config.SIMULATE_EMAIL or not has_credentials:
            print("\n" + "="*70)
            print(f"[PLACIFY EMAIL DISPATCH (SIMULATED / CONSOLE LOG)]")
            print(f"To: {recipient_email}")
            print(f"Subject: {subject}")
            print(f"Content Summary:\n{text_content or 'HTML formatted notification'}")
            print("="*70 + "\n")
            logger.info(f"Simulated email sent to {recipient_email} - Subject: {subject}")
            return True, "Email notification simulated successfully."

        # Real SMTP Delivery
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = Config.MAIL_DEFAULT_SENDER or Config.MAIL_USERNAME
            msg['To'] = recipient_email

            if text_content:
                msg.attach(MIMEText(text_content, 'plain', 'utf-8'))
            msg.attach(MIMEText(html_content, 'html', 'utf-8'))

            with smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT, timeout=10) as server:
                if Config.MAIL_USE_TLS:
                    server.starttls()
                server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
                server.send_message(msg)

            logger.info(f"Email successfully delivered to {recipient_email}")
            return True, "Email delivered successfully via Gmail SMTP."
        except Exception as e:
            logger.error(f"Failed to send email to {recipient_email}: {str(e)}")
            # Even if real SMTP fails, print to console so user / developer is never locked out!
            print(f"[PLACIFY EMAIL FALLBACK ERROR] SMTP failed: {str(e)}. Fallback log to {recipient_email} - {subject}")
            return False, f"SMTP transmission error: {str(e)}"

    @classmethod
    def send_registration_otp(cls, recipient_email: str, recipient_name: str, otp_code: str) -> tuple[bool, str]:
        """Send 6-digit email verification OTP for student registration."""
        safe_name = escape_html(recipient_name, quote=True)
        subject = f"{otp_code} is your Placify Account Verification Code"
        preheader = f"Your one-time email verification code is {otp_code}. Valid for 10 minutes."
        
        body = f"""
        <h2 style="margin-top:0; color:#1e293b; font-size:20px;">Welcome to Placify, {safe_name}!</h2>
        <p>Thank you for initiating your student registration. To verify your personal email address and activate your placement readiness dashboard, enter the 6-digit verification code below:</p>
        
        <div class="otp-box">
          <div class="otp-code">{otp_code}</div>
          <div class="otp-meta">This code will expire in <strong>10 minutes</strong>.</div>
        </div>

        <p style="font-size:13px; color:#64748b;">
          If you did not initiate this registration on the Placify portal, you can safely ignore this email.
        </p>
        """
        html = cls._create_html_wrapper("Verify Your Placify Email", preheader, body)
        text = f"Hello {recipient_name},\nYour Placify verification code is: {otp_code}\nValid for 10 minutes."
        return cls.send_email(recipient_email, subject, html, text)

    @classmethod
    def send_admin_login_otp(cls, recipient_email: str, recipient_name: str, otp_code: str) -> tuple[bool, str]:
        """Send a one-time code to verify an administrator sign-in."""
        safe_name = escape_html(recipient_name, quote=True)
        subject = f"{otp_code} is your Placify administrator sign-in code"
        preheader = "Use this one-time code to finish signing in to the Placify Admin Portal."
        body = f"""
        <h2 style="margin-top:0; color:#1e293b; font-size:20px;">Administrator sign-in verification</h2>
        <p>Hello {safe_name},</p>
        <p>Enter this one-time code to complete your sign-in to the Placify Admin Portal:</p>
        <div class="otp-box">
          <div class="otp-code">{otp_code}</div>
          <div class="otp-meta">This code expires in <strong>10 minutes</strong>.</div>
        </div>
        <p style="font-size:13px; color:#64748b;">If you did not initiate this sign-in, you can ignore this message.</p>
        """
        html = cls._create_html_wrapper("Placify Admin Sign-In", preheader, body)
        text = f"Hello {recipient_name},\nYour Placify Admin Portal sign-in code is: {otp_code}\nValid for 10 minutes."
        return cls.send_email(recipient_email, subject, html, text)

    @classmethod
    def send_password_reset_otp(cls, recipient_email: str, recipient_name: str, otp_code: str) -> tuple[bool, str]:
        """Send OTP for resetting forgotten password."""
        safe_name = escape_html(recipient_name, quote=True)
        subject = f"{otp_code} is your Placify Password Reset Code"
        preheader = f"Reset your Placify password using security code {otp_code}."
        
        body = f"""
        <h2 style="margin-top:0; color:#1e293b; font-size:20px;">Password Reset Request</h2>
        <p>Hello {safe_name}, we received a request to reset the password for your Placify account. Use the code below to complete the verification:</p>
        
        <div class="otp-box">
          <div class="otp-code">{otp_code}</div>
          <div class="otp-meta">This code will expire in <strong>10 minutes</strong>.</div>
        </div>

        <p style="font-size:13px; color:#64748b;">
          If you did not request a password reset, please secure your account immediately or notify your campus placement cell.
        </p>
        """
        html = cls._create_html_wrapper("Reset Your Password", preheader, body)
        text = f"Hello {recipient_name},\nYour password reset code is: {otp_code}\nValid for 10 minutes."
        return cls.send_email(recipient_email, subject, html, text)

    @classmethod
    def send_application_submitted_email(cls, recipient_email: str, recipient_name: str, internship_title: str, company_name: str) -> tuple[bool, str]:
        """Confirmation sent to student upon submitting an internship application."""
        subject = f"Application Received: {internship_title} at {company_name}"
        safe_name = escape_html(recipient_name, quote=True)
        safe_title = escape_html(internship_title, quote=True)
        safe_company = escape_html(company_name, quote=True)
        preheader = escape_html(f"Your application for {internship_title} at {company_name} was submitted successfully.")

        body = f"""
        <h2 style="margin-top:0; color:#1e293b; font-size:20px;">Application Submitted Successfully!</h2>
        <p>Dear {safe_name},</p>
        <p>Your application for the following internship position has been successfully recorded on Placify:</p>
        
        <div class="info-card">
          <p style="margin:0 0 6px 0;"><strong>Role:</strong> {safe_title}</p>
          <p style="margin:0 0 6px 0;"><strong>Company:</strong> {safe_company}</p>
          <p style="margin:0;"><strong>Current Status:</strong> <span class="badge badge-pending">Pending Review</span></p>
        </div>

        <p>The placement administration team and hiring coordinators will review your profile, skills, and resume. You can track your real-time application status directly in your Placify student dashboard.</p>
        """
        html = cls._create_html_wrapper("Application Received", preheader, body)
        text = f"Dear {recipient_name},\nYour application for {internship_title} at {company_name} has been received. Status: Pending Review."
        return cls.send_email(recipient_email, subject, html, text)

    @classmethod
    def send_application_status_email(cls, recipient_email: str, recipient_name: str, internship_title: str, company_name: str, new_status: str, remarks: str = None) -> tuple[bool, str]:
        """Notification sent when administrator changes status (Accepted, Rejected, Shortlisted)."""
        safe_name = escape_html(recipient_name, quote=True)
        safe_title = escape_html(internship_title, quote=True)
        safe_company = escape_html(company_name, quote=True)
        safe_status = escape_html(new_status, quote=True)
        badge_class = f"badge-{new_status.lower()}"
        subject = f"Application Update: {internship_title} at {company_name} - {new_status}"
        preheader = escape_html(f"Your internship application status has been updated to {new_status}.")

        remarks_block = ""
        if remarks and remarks.strip():
            remarks_block = f"""
            <div style="background:#f1f5f9; padding:15px; border-radius:8px; margin-top:15px;">
              <strong style="color:#475569; font-size:13px; display:block; margin-bottom:4px;">Reviewer Notes / Feedback:</strong>
              <p style="margin:0; font-style:italic; color:#1e293b;">"{escape_html(remarks.strip(), quote=True)}"</p>
            </div>
            """

        message_intro = {
            'Accepted': "Congratulations! We are delighted to inform you that your application has been <strong>ACCEPTED</strong>.",
            'Shortlisted': "Great news! Your profile has been <strong>SHORTLISTED</strong> for the next round of evaluation.",
            'Rejected': "Thank you for your interest and the effort you invested. After careful review, we regret to inform you that your application was not selected at this time."
        }.get(new_status, f"Your application status has been updated to <strong>{new_status}</strong>.")

        body = f"""
        <h2 style="margin-top:0; color:#1e293b; font-size:20px;">Internship Application Update</h2>
        <p>Dear {safe_name},</p>
        <p>{message_intro}</p>
        
        <div class="info-card">
          <p style="margin:0 0 6px 0;"><strong>Role:</strong> {safe_title}</p>
          <p style="margin:0 0 6px 0;"><strong>Company:</strong> {safe_company}</p>
          <p style="margin:0;"><strong>Updated Status:</strong> <span class="badge {badge_class}">{safe_status}</span></p>
        </div>

        {remarks_block}

        <p style="margin-top:20px;">
          Log into your Placify dashboard anytime to view details, practice aptitude and HR questions, and continue sharpening your placement readiness.
        </p>
        """
        html = cls._create_html_wrapper(f"Application Status: {new_status}", preheader, body)
        text = f"Dear {recipient_name},\nYour application for {internship_title} at {company_name} is now: {new_status}.\nRemarks: {remarks or 'None'}"
        return cls.send_email(recipient_email, subject, html, text)
