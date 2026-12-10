from database.db import get_db

class NotificationService:
    @staticmethod
    def create_notification(student_id: int, title: str, message: str, notif_type: str = 'info') -> bool:
        """Create an in-app notification record in MariaDB."""
        try:
            with get_db() as (cursor, conn):
                cursor.execute(
                    """
                    INSERT INTO notifications (student_id, title, message, type, is_read)
                    VALUES (%s, %s, %s, %s, FALSE)
                    """,
                    (student_id, title, message, notif_type)
                )
            return True
        except Exception as e:
            print(f"Error creating notification: {e}")
            return False

    @staticmethod
    def get_student_notifications(student_id: int, limit: int = 15, unread_only: bool = False):
        """Fetch notifications for a student."""
        try:
            with get_db() as (cursor, conn):
                if unread_only:
                    cursor.execute(
                        """
                        SELECT * FROM notifications 
                        WHERE student_id = %s AND is_read = FALSE 
                        ORDER BY created_at DESC LIMIT %s
                        """,
                        (student_id, limit)
                    )
                else:
                    cursor.execute(
                        """
                        SELECT * FROM notifications 
                        WHERE student_id = %s 
                        ORDER BY created_at DESC LIMIT %s
                        """,
                        (student_id, limit)
                    )
                return cursor.fetchall()
        except Exception as e:
            print(f"Error fetching notifications: {e}")
            return []

    @staticmethod
    def get_unread_count(student_id: int) -> int:
        """Count unread notifications for student badge."""
        try:
            with get_db() as (cursor, conn):
                cursor.execute(
                    "SELECT COUNT(*) AS cnt FROM notifications WHERE student_id = %s AND is_read = FALSE",
                    (student_id,)
                )
                res = cursor.fetchone()
                return res['cnt'] if res else 0
        except Exception:
            return 0

    @staticmethod
    def mark_all_as_read(student_id: int) -> bool:
        """Mark all notifications as read."""
        try:
            with get_db() as (cursor, conn):
                cursor.execute(
                    "UPDATE notifications SET is_read = TRUE WHERE student_id = %s",
                    (student_id,)
                )
            return True
        except Exception:
            return False
