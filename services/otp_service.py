import secrets
import json
import threading
from time import monotonic
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db

class OTPService:
    _demo_codes = {}
    _demo_codes_lock = threading.Lock()

    @classmethod
    def store_demo_otp(cls, email: str, verification_type: str, otp: str, expiry_minutes: int = 10) -> None:
        now = monotonic()
        key = (email, verification_type)
        with cls._demo_codes_lock:
            expired_keys = [stored_key for stored_key, (_, expires_at) in cls._demo_codes.items() if expires_at <= now]
            for expired_key in expired_keys:
                cls._demo_codes.pop(expired_key, None)
            cls._demo_codes[key] = (otp, now + expiry_minutes * 60)

    @classmethod
    def get_demo_otp(cls, email: str, verification_type: str) -> str | None:
        key = (email, verification_type)
        with cls._demo_codes_lock:
            stored = cls._demo_codes.get(key)
            if stored is None:
                return None
            otp, expires_at = stored
            if expires_at <= monotonic():
                cls._demo_codes.pop(key, None)
                return None
            return otp

    @classmethod
    def clear_demo_otp(cls, email: str, verification_type: str) -> None:
        with cls._demo_codes_lock:
            cls._demo_codes.pop((email, verification_type), None)

    @staticmethod
    def generate_otp() -> str:
        """Generate a cryptographically secure 6-digit numeric OTP."""
        return f"{secrets.randbelow(900000) + 100000}"

    @classmethod
    def create_verification_record(cls, email: str, verification_type: str = 'registration', pending_data: dict = None, expiry_minutes: int = 10) -> tuple[str, bool, str]:
        """
        Creates an OTP, hashes it, and stores it in MariaDB.
        Returns (raw_otp, success, message).
        """
        otp = cls.generate_otp()
        otp_hash = generate_password_hash(otp)
        expires_at = datetime.now() + timedelta(minutes=expiry_minutes)
        payload_str = json.dumps(pending_data) if pending_data else None

        try:
            with get_db() as (cursor, conn):
                # Invalidate any active previous unused OTPs for this email and type
                cursor.execute(
                    """
                    UPDATE email_verification 
                    SET is_used = TRUE 
                    WHERE email = %s AND verification_type = %s AND is_used = FALSE
                    """,
                    (email, verification_type)
                )

                # Insert new OTP record
                cursor.execute(
                    """
                    INSERT INTO email_verification 
                    (email, otp_hash, verification_type, pending_data, attempts, expires_at, is_used) 
                    VALUES (%s, %s, %s, %s, 0, %s, FALSE)
                    """,
                    (email, otp_hash, verification_type, payload_str, expires_at)
                )

            cls.clear_demo_otp(email, verification_type)
            return otp, True, "OTP generated and stored successfully."
        except Exception as e:
            return "", False, f"Failed to store OTP: {str(e)}"

    @classmethod
    def verify_otp(cls, email: str, submitted_otp: str, verification_type: str = 'registration') -> tuple[bool, str, dict | None]:
        """
        Verify submitted OTP against database record.
        Enforces 10-minute expiry and max 5 attempts.
        Returns (is_valid, message, pending_data).
        """
        submitted_otp = str(submitted_otp).strip()
        if not submitted_otp or len(submitted_otp) != 6:
            return False, "Please provide a valid 6-digit verification code.", None

        try:
            with get_db() as (cursor, conn):
                cursor.execute(
                    """
                    SELECT id, otp_hash, pending_data, attempts, expires_at, is_used 
                    FROM email_verification 
                    WHERE email = %s AND verification_type = %s AND is_used = FALSE 
                    ORDER BY id DESC LIMIT 1
                    """,
                    (email, verification_type)
                )
                record = cursor.fetchone()

                if not record:
                    return False, "No active verification code found for this email. Please request a new one.", None

                # Check attempts
                if record['attempts'] >= 5:
                    cursor.execute("UPDATE email_verification SET is_used = TRUE WHERE id = %s", (record['id'],))
                    cls.clear_demo_otp(email, verification_type)
                    return False, "Too many incorrect attempts. This OTP has been invalidated for security. Please request a new code.", None

                # Check expiry
                if datetime.now() > record['expires_at']:
                    cursor.execute("UPDATE email_verification SET is_used = TRUE WHERE id = %s", (record['id'],))
                    cls.clear_demo_otp(email, verification_type)
                    return False, "The verification code has expired. Please request a new code.", None

                # Verify hash
                if not check_password_hash(record['otp_hash'], submitted_otp):
                    new_attempts = record['attempts'] + 1
                    cursor.execute("UPDATE email_verification SET attempts = %s WHERE id = %s", (new_attempts, record['id']))
                    remaining = 5 - new_attempts
                    return False, f"Invalid verification code. {remaining} attempt(s) remaining.", None

                # Mark as used
                cursor.execute("UPDATE email_verification SET is_used = TRUE WHERE id = %s", (record['id'],))
                cls.clear_demo_otp(email, verification_type)

                pending_data = None
                if record['pending_data']:
                    try:
                        pending_data = json.loads(record['pending_data'])
                    except Exception:
                        pending_data = None

                return True, "Verification successful.", pending_data

        except Exception as e:
            return False, f"Verification failed due to database error: {str(e)}", None
