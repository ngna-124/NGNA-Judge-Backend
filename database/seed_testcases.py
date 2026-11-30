from database.db import get_connection

# Жич: Бодлого бүрийн доорх subtask-уудын ID-тай тааруулж өгөх хэрэгтэй
# Энд жишээ болгож subtask_id-аар нь бүлэглэв
testcases = {
    # subtask_id: [(input, expected_output), ...]
    1: [  # 10001 бодлогын 1-р subtask-ийн тестүүд
        ("10 20\n", "30\n"),
        ("100 200\n", "300\n"),
        ("-5 12\n", "7\n"),
        ("0 0\n", "0\n"),
        ("999 1\n", "1000\n")
    ],
    2: [  # 10002 бодлогын 1-р subtask-ийн тестүүд
        ("12 18\n", "6\n"),
        ("100 25\n", "25\n"),
        ("7 13\n", "1\n"),
        ("48 36\n", "12\n"),
        ("100 100\n", "100\n")
    ]
}

def seed_testcases():
    with get_connection() as conn:
        for subtask_id, cases in testcases.items():

            existing = conn.execute(
                "SELECT COUNT(*) FROM testcases WHERE subtask_id = ?",
                (subtask_id,)
            ).fetchone()[0]

            if existing > 0:
                print(f"Subtask {subtask_id}: already has testcases")
                continue

            for input_data, expected_output in cases:
                conn.execute("""
                    INSERT INTO testcases
                    (subtask_id, input, expected_output, is_sample)
                    VALUES (?, ?, ?, ?)
                """, (
                    subtask_id,
                    input_data,
                    expected_output,
                    0
                ))

            print(
                f"Subtask {subtask_id}: "
                f"{len(cases)} testcases inserted"
            )
        conn.commit()

if __name__ == "__main__":
    seed_testcases()
