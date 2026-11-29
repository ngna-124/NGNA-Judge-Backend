
import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "ngna.db"


@contextmanager
def get_connection():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def init_db():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS problems (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                time_limit INTEGER NOT NULL,
                memory_limit INTEGER NOT NULL,
                difficulty TEXT DEFAULT 'Easy',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS testcases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER NOT NULL,
                input_data TEXT NOT NULL,
                expected_output TEXT NOT NULL,
                is_sample INTEGER DEFAULT 0,

                FOREIGN KEY (problem_id)
                    REFERENCES problems(id)
                    ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                problem_id INTEGER NOT NULL,
                source_code TEXT NOT NULL,
                language TEXT DEFAULT 'cpp20',
                status TEXT DEFAULT 'Pending',
                execution_time REAL,
                memory_used REAL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id),

                FOREIGN KEY (problem_id)
                    REFERENCES problems(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS submission_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submission_id INTEGER NOT NULL,
                testcase_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                execution_time REAL,
                memory_used REAL,

                FOREIGN KEY (submission_id)
                    REFERENCES submissions(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (testcase_id)
                    REFERENCES testcases(id)
            )
        """)

        # Performance indexes
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_submissions_user
            ON submissions(user_id, id DESC)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_submissions_problem
            ON submissions(problem_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_results_submission
            ON submission_results(submission_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_testcases_problem
            ON testcases(problem_id)
        """)

    print("NGNA Database initialized successfully!")


def seed_problems():

    problems = [
        (
            10001,
            "Хоёр тооны нийлбэр",
            "Өгөгдсөн хоёр бүхэл тооны нийлбэрийг ол.",
            2000,
            256,
            "Easy"
        ),
        (
            10002,
            "Хамгийн их ерөнхий хуваагч",
            "Өгөгдсөн хоёр бүхэл тооны ХИЕХ-ийг ол.",
            2000,
            512,
            "Easy"
        )
    ]

    with get_connection() as conn:

        conn.executemany("""
            INSERT OR IGNORE INTO problems
            (id, title, description, time_limit, memory_limit, difficulty)
            VALUES (?, ?, ?, ?, ?, ?)
        """, problems)

    print("Problems inserted successfully!")

def get_guest_user_id():

    with get_connection() as conn:

        conn.execute("""
            INSERT OR IGNORE INTO users (
                username,
                email,
                password_hash
            )
            VALUES (?, ?, ?)
        """, (
            "ngna_guest",
            "guest@ngna.local",
            "GUEST_ACCOUNT_NO_LOGIN"
        ))

        user = conn.execute("""
            SELECT id
            FROM users
            WHERE username = ?
        """, ("ngna_guest",)).fetchone()

        return user["id"]


if __name__ == "__main__":
    init_db()
    seed_problems()
