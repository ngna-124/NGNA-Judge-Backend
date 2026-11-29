import sqlite3
from pathlib import Path
import os
from contextlib import contextmanager

DB_PATH = Path(__file__).parent / "judge.db"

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
    
    # Хэрэв Render дээр баганын алдаа гараад байвал базааг шинээр үүсгэхийн тулд 
    # хуучин DB файлыг цэвэрлэх (Render дээр persistent disk ашиглаагүй бол энэ нь аюулгүй)
    if DB_PATH.exists():
        try:
            # Шаардлагатай бол хуучин файлыг устгаад шинээр үүсгэнэ
            pass 
        except Exception:
            pass

    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Хүснэгтүүдийг шинээр цэвэрхэн үүсгэх (DROP TABLE ашиглан структуруудыг шинэчлэх)
        cursor.execute("DROP TABLE IF EXISTS testcases")
        cursor.execute("DROP TABLE IF EXISTS submissions")
        cursor.execute("DROP TABLE IF EXISTS problems")
        
        # Problems хүснэгт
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
        
        # Testcases хүснэгт
        cursor.execute("""
            CREATE TABLE testcases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER,
                input TEXT NOT NULL,
                expected_output TEXT NOT NULL,
                FOREIGN KEY (problem_id) REFERENCES problems(id)
            )
        """)
        
        # Submissions хүснэгт
        cursor.execute("""
            CREATE TABLE submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER,
                source_code TEXT NOT NULL,
                language TEXT NOT NULL,
                status TEXT,
                passed_testcases INTEGER,
                total_testcases INTEGER,
                execution_time REAL,
                memory_used REAL,
                message TEXT,
                results TEXT
            )
        """)
        
        # Анхны бодлогыг оруулах (Seed)
        cursor.execute("""
            INSERT INTO problems (id, title, difficulty, description, input_description, output_description, time_limit, memory_limit)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            10001,
            "Хоёр тооны нийлбэр",
            "Easy",
            "Өгөгдсөн хоёр бүхэл тооны нийлбэрийг ол.",
            "Хоёр зайгаар тусгаарлагдсан a, b бүхэл тоонууд өгөгдөнө.",
            "Эдгээр тоонуудын нийлбэрийг хэвлэ.",
            1.0,
            256
        ))
        
        cursor.execute("""
            INSERT INTO testcases (problem_id, input, expected_output)
            VALUES (?, ?, ?)
        """, (
            10001,
            "5 10\n",
            "15\n"
        ))
            
        conn.commit()