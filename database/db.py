import sys
from pathlib import Path

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import pymysql
import pymysql.cursors
from contextlib import contextmanager
from werkzeug.security import generate_password_hash
from config import Config

def get_db_connection(database=Config.DB_NAME):
    """
    Establish a connection to MariaDB / MySQL.
    """
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=database,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )

@contextmanager
def get_db(database=Config.DB_NAME):
    """
    Context manager that yields a cursor and connection,
    handles commits automatically and rolls back on error.
    """
    conn = get_db_connection(database=database)
    cursor = conn.cursor()
    try:
        yield cursor, conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

def check_db_connection():
    """
    Check if MariaDB server is reachable.
    Returns (True, message) or (False, error_message).
    """
    try:
        # Connect to server without database first to check server availability
        conn = pymysql.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            charset='utf8mb4',
            connect_timeout=3
        )
        version = conn.get_server_info()
        conn.close()
        return True, f"Connected to MariaDB/MySQL successfully (Version: {version})"
    except Exception as e:
        return False, (
            f"Unable to connect to MariaDB server at {Config.DB_HOST}:{Config.DB_PORT}. "
            f"Details: {str(e)}. Please ensure MariaDB/XAMPP MySQL is running."
        )

def init_db(schema_path=None):
    """
    Create the database if it doesn't exist and run schema.sql.
    """
    if schema_path is None:
        schema_path = Path(__file__).resolve().parent / 'schema.sql'

    # Connect to MySQL server without selecting database
    conn = pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        charset='utf8mb4',
        autocommit=True
    )
    cursor = conn.cursor()

    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        cursor.execute(f"USE `{Config.DB_NAME}`;")

        # Read and execute schema statements
        with open(schema_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        # Split commands by semicolon, ignoring comments
        statements = []
        current = []
        for line in sql_script.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith('--') or stripped.startswith('/*'):
                continue
            current.append(line)
            if stripped.endswith(';'):
                statement = '\n'.join(current)
                statements.append(statement)
                current = []

        for statement in statements:
            stmt = statement.strip()
            if stmt:
                cursor.execute(stmt)

        return True, "Database initialized successfully with all 17 tables."
    except Exception as e:
        return False, f"Failed to initialize database: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def seed_db(seed_path=None):
    """
    Execute seed_data.sql into placify_db.
    """
    if seed_path is None:
        seed_path = Path(__file__).resolve().parent / 'seed_data.sql'

    conn = get_db_connection(database=Config.DB_NAME)
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM skills WHERE name = 'Python') AS has_skills,
                (SELECT COUNT(*) FROM internships WHERE title = 'Software Engineering Intern - 2026') AS has_internships,
                (SELECT COUNT(*) FROM aptitude_questions WHERE question_text = 'A can complete a piece of work in 12 days and B can complete the same work in 18 days. If they work together, in how many days will the work be completed?') AS has_aptitude,
                (SELECT COUNT(*) FROM hr_questions WHERE question_title = 'Tell me about yourself.') AS has_hr
        """)
        seed_markers = cursor.fetchone()
        if all(seed_markers.values()):
            conn.rollback()
            return True, "Seed data is already present; no duplicate records were added."

        with open(seed_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        # Split by semicolon
        statements = []
        current = []
        for line in sql_script.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith('--') or stripped.startswith('/*'):
                continue
            current.append(line)
            if stripped.endswith(';'):
                statement = '\n'.join(current)
                statements.append(statement)
                current = []

        for statement in statements:
            stmt = statement.strip()
            if stmt:
                cursor.execute(stmt)

        conn.commit()
        return True, "Seed data (skills, internships, aptitude & HR questions) loaded successfully."
    except Exception as e:
        conn.rollback()
        return False, f"Failed to seed database: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def create_admin_account(username, email, password, full_name="System Administrator"):
    """
    Securely create the first administrator account without overwriting existing accounts.
    """
    if not username or not email or not password or len(password) < 12:
        return False, "Username, email, and a password of at least 12 characters are required."

    password_hash = generate_password_hash(password)
    with get_db() as (cursor, conn):
        cursor.execute("SELECT id FROM admins WHERE username = %s OR email = %s", (username, email))
        existing = cursor.fetchone()
        if existing:
            return False, "An administrator with that username or email already exists."

        cursor.execute(
            "INSERT INTO admins (username, email, password_hash, full_name, role) VALUES (%s, %s, %s, %s, 'admin')",
            (username, email, password_hash, full_name)
        )
        return True, f"Admin account '{username}' created successfully."

if __name__ == '__main__':
    from getpass import getpass

    import sys
    action = sys.argv[1] if len(sys.argv) > 1 else 'init'
    if action == 'init':
        success, msg = init_db()
        print(msg)
        if success:
            s_success, s_msg = seed_db()
            print(s_msg)
    elif action == 'seed':
        s_success, s_msg = seed_db()
        print(s_msg)
    elif action == 'admin':
        if len(sys.argv) < 4:
            print('Usage: python database/db.py admin <username> <email>')
            sys.exit(2)
        username = sys.argv[2]
        email = sys.argv[3]
        password = getpass('New admin password (at least 12 characters): ')
        confirm_password = getpass('Confirm admin password: ')
        if password != confirm_password:
            print('Passwords do not match.')
            sys.exit(1)
        success, msg = create_admin_account(username, email, password)
        print(msg)
        sys.exit(0 if success else 1)
    elif action == 'check':
        success, msg = check_db_connection()
        print(msg)
