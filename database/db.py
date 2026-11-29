import sqlite3
import json
from pathlib import Path
from contextlib import contextmanager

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

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    if DB_PATH.exists():
        try:
            DB_PATH.unlink()
        except Exception:
            pass

    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Хүснэгтүүдийг үүсгэх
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
        
        cursor.execute("""
            CREATE TABLE testcases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER,
                input TEXT NOT NULL,
                expected_output TEXT NOT NULL,
                FOREIGN KEY (problem_id) REFERENCES problems(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 1,
                problem_id INTEGER,
                source_code TEXT NOT NULL,
                language TEXT NOT NULL,
                status TEXT,
                passed_testcases INTEGER,
                total_testcases INTEGER,
                execution_time REAL,
                memory_used REAL,
                message TEXT,
                results TEXT,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (problem_id) REFERENCES problems(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE submission_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submission_id INTEGER,
                testcase_id INTEGER,
                status TEXT,
                execution_time REAL,
                memory_used REAL,
                FOREIGN KEY (submission_id) REFERENCES submissions(id),
                FOREIGN KEY (testcase_id) REFERENCES testcases(id)
            )
        """)
        
        # JSON файлаас бодлогуудыг уншиж автоматаар оруулах (Seed)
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
                        p.get("time_limit", 1000.0),
                        p.get("memory_limit", 256)
                    ))
                    
                    for tc in p.get("testcases", []):
                        cursor.execute("""
                            INSERT INTO testcases (problem_id, input, expected_output)
                            VALUES (?, ?, ?)
                        """, (
                            p["id"],
                            tc["input"],
                            tc["expected_output"]
                        ))
            
        conn.commit()