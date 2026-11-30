import os
from pathlib import Path
from database.db import get_connection

def seed_testcases():
    testcases_dir = Path("testcases")
    if not testcases_dir.exists():
        print("Testcases directory not found!")
        return

    with get_connection() as conn:
        # Бодлогын хавтас бүрээр гүйх (жишээ нь: 10001, 10002)
        for problem_dir in testcases_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            try:
                problem_id = int(problem_dir.name)
            except ValueError:
                continue

            print(f"Processing problem {problem_id}...")

            # Эхлээд тухайн бодлогод харгалзах subtask үүсгэх (Хэрэв байхгүй бол)
            # Энд жишээ нь бүх тестүүдийг 1-р subtask-д хамааруулах эсвэл файлын нэрнээс салгаж болно
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM subtasks WHERE problem_id = ? AND subtask_id = 1",
                (problem_id,)
            )
            subtask_row = cursor.fetchone()

            if subtask_row:
                subtask_db_id = subtask_row[0]
            else:
                cursor.execute(
                    "INSERT INTO subtasks (problem_id, subtask_id, name, points) VALUES (?, 1, 'Subtask 1', 100)",
                    (problem_id,)
                )
                subtask_db_id = cursor.lastrowid
                conn.commit()

            # Файлуудыг хосоор нь олж унших (1.in, 1.out гэх мэт)
            in_files = sorted(problem_dir.glob("*.in"))
            for in_file in in_files:
                test_name = in_file.stem  # Жишээ нь: "1"
                out_file = problem_dir / f"{test_name}.out"

                if not out_file.exists():
                    continue

                input_data = in_file.read_text(encoding="utf-8")
                expected_output = out_file.read_text(encoding="utf-8")

                # Тест аль хэдийн орсон эсэхийг шалгах
                existing = conn.execute(
                    "SELECT COUNT(*) FROM testcases WHERE subtask_id = ? AND input = ?",
                    (subtask_db_id, input_data)
                ).fetchone()[0]

                if existing == 0:
                    conn.execute("""
                        INSERT INTO testcases
                        (subtask_id, input, expected_output, is_sample)
                        VALUES (?, ?, ?, ?)
                    """, (subtask_db_id, input_data, expected_output, 1 if test_name == "1" else 0))
                    print(f"  -> Added test case {test_name}")

        conn.commit()
    print("Seeding completed successfully!")

if __name__ == "__main__":
    seed_testcases()
```[cite: 3]

---

### 2. Хийх ёстой дараагийн алхмууд:

1. **Файлаа шинэчлэх:** Дээрх кодыг `seed_testcases.py` файлдаа хуулж тавиад GitHub руу `push` хийнэ[cite: 3].
2. **10002 бодлогын тестүүдийг засах:** Хэрэв `testcases/10002/` хавтас доторх `.in` болон `.out` файлууд дээр буруу утга байвал тэдгээрийг бодлогынхоо өгүүлбэртэй яг тааруулан засч оруулна (GitHub дээр шууд файл руу ороод засварлаж болно).
3. **Датабаазаа шинэчлэх (Re-seed):** Сервер эсвэл локал орчин дээрээ `python seed_testcases.py` скриптийг ажиллуулж датабаазаа шинэ тестүүдээр шинэчилнэ[cite: 3].

Үүнийг хийснээр таны хүссэн шиг `testcases` хавтас доторх файлууд автоматаар уншигдаж, датабааз руу орох бөгөөд 10002 бодлогын тестүүд ч өгүүлбэртэйгээ яг таарч зөв шалгагддаг болно[cite: 3]!
