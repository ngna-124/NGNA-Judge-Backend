import sqlite3
import json
from pathlib import Path
from contextlib import contextmanager
from flask import g
from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).parent / "judge.db"
JSON_PATH = Path(__file__).parent / "problems.json"

@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def get_db():
    """Flask request бүрт өгөгдлийн сангийн холболтыг удирдах"""
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    if DB_PATH.exists():
        try:
            DB_PATH.unlink()
        except Exception:
            pass

    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 1. Users хүснэгт
        cursor.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                score INTEGER DEFAULT 0,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Анхны жишээ хэрэглэгч (admin)
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        """, ("admin", "admin@gmail.com", generate_password_hash("admin123"), "admin"))

        # 2. Problems хүснэгт
        cursor.execute("""
            CREATE TABLE problems (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                description TEXT NOT NULL,
                input_description TEXT,
                output_description TEXT,
                time_limit REAL DEFAULT 2.0,
                memory_limit INTEGER DEFAULT 256
            )
        """)
        
        # 3. Subtasks хүснэгт (Шинээр нэмэгдсэн)
        cursor.execute("""
            CREATE TABLE subtasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER,
                name TEXT,
                points INTEGER NOT NULL,
                FOREIGN KEY (problem_id) REFERENCES problems(id)
            )
        """)

        # 4. Testcases хүснэгт (subtask_id-тай холбогдсон)
        cursor.execute("""
            CREATE TABLE testcases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subtask_id INTEGER,
                input TEXT NOT NULL,
                expected_output TEXT NOT NULL,
                FOREIGN KEY (subtask_id) REFERENCES subtasks(id)
            )
        """)
        
        # 5. Submissions хүснэгт (Нийт оноо болон max_score дэмждэг болсон)
        cursor.execute("""
            CREATE TABLE submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 1,
                problem_id INTEGER,
                source_code TEXT NOT NULL,
                language TEXT NOT NULL,
                status TEXT,
                total_score INTEGER DEFAULT 0,
                max_score INTEGER DEFAULT 0,
                execution_time REAL,
                memory_used REAL,
                message TEXT,
                results TEXT,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (problem_id) REFERENCES problems(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # 6. Submission Subtasks хүснэгт (Subtask тус бүрийн үр дүн хадгалах)
        cursor.execute("""
            CREATE TABLE submission_subtasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submission_id INTEGER,
                subtask_id INTEGER,
                status TEXT,
                earned_points INTEGER,
                FOREIGN KEY (submission_id) REFERENCES submissions(id),
                FOREIGN KEY (subtask_id) REFERENCES subtasks(id)
            )
        """)
        
        # JSON файлаас бодлого, subtask болон тестүүдийг уншиж оруулах
        if JSON_PATH.exists():
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                problems_data = json.load(f)
                
                for p in problems_data:
                    cursor.execute("""
                        INSERT INTO problems (id, title, difficulty, description, input_description, output_description, time_limit, memory_limit)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        p["id"],
                        p["title"],
                        p["difficulty"],
                        p["description"],
                        p.get("input_description"),
                        p.get("output_description"),
                        p.get("time_limit", 2.0),
                        p.get("memory_limit", 256)
                    ))
                    
                    # Subtasks болон testcases оруулах
                    subtasks = p.get("subtasks", [])
                    if subtasks:
                        for st in subtasks:
                            cursor.execute("""
                                INSERT INTO subtasks (problem_id, name, points)
                                VALUES (?, ?, ?)
                            """, (
                                p["id"],
                                st.get("name", f"Subtask"),
                                st.get("points", 10)
                            ))
                            subtask_id = cursor.lastrowid
                            
                            for tc in st.get("testcases", []):
                                cursor.execute("""
                                    INSERT INTO testcases (subtask_id, input, expected_output)
                                    VALUES (?, ?, ?)
                                """, (
                                    subtask_id,
                                    tc["input"],
                                    tc["expected_output"]
                                ))
                    else:
                        # Хэрэв JSON дээр subtask байхгүй бол хуучин testcase-уудыг нэг default subtask-т оруулах
                        cursor.execute("""
                            INSERT INTO subtasks (problem_id, name, points)
                            VALUES (?, ?, ?)
                        """, (p["id"], "Default Subtask", 100))
                        subtask_id = cursor.lastrowid
                        
                        for tc in p.get("testcases", []):
                            cursor.execute("""
                                INSERT INTO testcases (subtask_id, input, expected_output)
                                VALUES (?, ?, ?)
                            """, (
                                subtask_id,
                                tc["input"],
                                tc["expected_output"]
                            ))
            
        conn.commit()
