from database.db import get_connection


testcases = {
    10001: [
        ("10 20\n", "30\n"),
        ("100 200\n", "300\n"),
        ("-5 12\n", "7\n"),
        ("0 0\n", "0\n"),
        ("999 1\n", "1000\n")
    ],

    10002: [
        ("12 18\n", "6\n"),
        ("100 25\n", "25\n"),
        ("7 13\n", "1\n"),
        ("48 36\n", "12\n"),
        ("100 100\n", "100\n")
    ]
}


def seed_testcases():
    with get_connection() as conn:

        for problem_id, cases in testcases.items():

            existing = conn.execute(
                "SELECT COUNT(*) FROM testcases WHERE problem_id = ?",
                (problem_id,)
            ).fetchone()[0]

            if existing > 0:
                print(f"Problem {problem_id}: already has testcases")
                continue

            for input_data, expected_output in cases:

                conn.execute("""
                    INSERT INTO testcases
                    (problem_id, input_data, expected_output, is_sample)
                    VALUES (?, ?, ?, ?)
                """, (
                    problem_id,
                    input_data,
                    expected_output,
                    0
                ))

            print(
                f"Problem {problem_id}: "
                f"{len(cases)} testcases inserted"
            )


if __name__ == "__main__":
    seed_testcases()