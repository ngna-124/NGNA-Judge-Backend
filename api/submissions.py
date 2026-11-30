import os
from flask import Blueprint, request, jsonify
from database.db import get_connection
from engine.judge import judge_submission

submissions_bp = Blueprint("submissions", __name__)

DEFAULT_USER_ID = 1

def load_testcases_from_files(problem_id):
    """Фолдер дотроос .in болон .out файлуудыг уншиж testcases массив үүсгэх"""
    testcases = []
    test_dir = os.path.join("testcases", str(problem_id))
    
    if not os.path.exists(test_dir):
        return []
    
    in_files = sorted([f for f in os.listdir(test_dir) if f.endswith('.in')])
    
    for in_file in in_files:
        base_name = os.path.splitext(in_file)[0]
        out_file = f"{base_name}.out"
        
        in_path = os.path.join(test_dir, in_file)
        out_path = os.path.join(test_dir, out_file)
        
        if os.path.exists(out_path):
            with open(in_path, 'r', encoding='utf-8') as f:
                inp = f.read()
            with open(out_path, 'r', encoding='utf-8') as f:
                out = f.read()
            testcases.append({
                "id": base_name,
                "input": inp,
                "expected_output": out
            })
            
    return testcases


@submissions_bp.route("/submissions", methods=["POST"])
def create_submission():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body is required"}), 400

    problem_id = data.get("problem_id")
    source_code = data.get("source_code")
    language = data.get("language", "cpp20")

    if problem_id is None:
        return jsonify({"error": "problem_id is required"}), 400

    if not isinstance(source_code, str) or not source_code.strip():
        return jsonify({"error": "source_code is required"}), 400

    try:
        problem_id = int(problem_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid problem_id"}), 400

    if problem_id <= 0:
        return jsonify({"error": "Invalid problem_id"}), 400

    if len(source_code) > 100000:
        return jsonify({"error": "Source code is too large"}), 413

    if language != "cpp20":
        return jsonify({"error": "Currently only cpp20 is supported"}), 400

    # Load problem limits from DB
    with get_connection() as conn:
        problem = conn.execute("""
            SELECT id, time_limit, memory_limit
            FROM problems
            WHERE id = ?
        """, (problem_id,)).fetchone()

        if problem is None:
            return jsonify({"error": "Problem not found"}), 404

        cursor = conn.execute("""
            INSERT INTO submissions (
                user_id, problem_id, source_code, language, status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (DEFAULT_USER_ID, problem_id, source_code, language, "Pending"))

        submission_id = cursor.lastrowid

    # Файлаас тестүүдийг ачаалж байна
    testcase_files = load_testcases_from_files(problem_id)

    if not testcase_files:
        return jsonify({"error": "No testcase files found for this problem"}), 500

    testcases_for_judge = [
        {
            "input": tc["input"],
            "output": tc["expected_output"]
        }
        for tc in testcase_files
    ]

    time_limit = max(0.1, problem["time_limit"] / 1000)

    # Judge execution
    try:
        judge_result = judge_submission(
            source_code=source_code,
            testcases=testcases_for_judge,
            time_limit=time_limit,
            memory_limit_mb=problem["memory_limit"]
        )

        if not isinstance(judge_result, dict):
            raise ValueError("Invalid judge result")

    except Exception:
        judge_result = {
            "status": "RE",
            "message": "Internal judging error",
            "results": []
        }

    final_status = judge_result.get("status", "RE")

    valid_results = []
    total_execution_time = 0.0
    peak_memory_used = 0.0

    for result in judge_result.get("results", []):
        try:
            testcase_number = int(result["testcase"])
            execution_time = float(result.get("time", 0))
            memory_used = float(result.get("memory_used", 0))
            testcase_status = result["status"]

            if not 1 <= testcase_number <= len(testcase_files):
                continue

            tc_id = testcase_files[testcase_number - 1]["id"]

            valid_results.append({
                "testcase_id": str(tc_id),
                "status": testcase_status,
                "execution_time": execution_time,
                "memory_used": memory_used
            })

            total_execution_time += execution_time
            peak_memory_used = max(peak_memory_used, memory_used)

        except (KeyError, TypeError, ValueError):
            continue

    with get_connection() as conn:
        conn.execute("""
            UPDATE submissions
            SET status = ?, execution_time = ?, memory_used = ?
            WHERE id = ? AND user_id = ?
        """, (final_status, total_execution_time, peak_memory_used, submission_id, DEFAULT_USER_ID))

    return jsonify({
        "message": "Submission judged successfully",
        "submission": {
            "id": submission_id,
            "problem_id": problem_id,
            "language": language,
            "status": final_status,
            "execution_time": round(total_execution_time, 6),
            "memory_used": round(peak_memory_used, 3),
            "total_testcases": len(testcase_files),
            "passed_testcases": sum(1 for r in valid_results if r["status"] == "AC"),
            "result": judge_result
        }
    }), 201


@submissions_bp.route("/submissions", methods=["GET"])
def get_submissions():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, problem_id, language, status, execution_time, memory_used, submitted_at
            FROM submissions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 50
        """, (DEFAULT_USER_ID,)).fetchall()

    submissions = [dict(row) for row in rows]
    return jsonify({"submissions": submissions, "count": len(submissions)}), 200
