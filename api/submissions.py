
from flask import Blueprint, request, jsonify, g

from database.db import get_connection
from middleware.auth import token_required
from engine.judge import judge_submission


submissions_bp = Blueprint("submissions", __name__)


# -----------------------------------------
# POST /submissions
# Submit and judge source code
# -----------------------------------------

@submissions_bp.route("/submissions", methods=["POST"])
@token_required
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
        return jsonify({
            "error": "Currently only cpp20 is supported"
        }), 400

    # Load problem and testcases
    with get_connection() as conn:

        problem = conn.execute("""
            SELECT id, time_limit, memory_limit
            FROM problems
            WHERE id = ?
        """, (problem_id,)).fetchone()

        if problem is None:
            return jsonify({"error": "Problem not found"}), 404

        testcase_rows = conn.execute("""
            SELECT id, input_data, expected_output
            FROM testcases
            WHERE problem_id = ?
            ORDER BY id ASC
        """, (problem_id,)).fetchall()

        if not testcase_rows:
            return jsonify({
                "error": "No testcases configured for this problem"
            }), 500

        cursor = conn.execute("""
            INSERT INTO submissions (
                user_id,
                problem_id,
                source_code,
                language,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            g.current_user["id"],
            problem_id,
            source_code,
            language,
            "Pending"
        ))

        submission_id = cursor.lastrowid

    # Prepare testcases
    testcases = [
        {
            "input": row["input_data"],
            "output": row["expected_output"]
        }
        for row in testcase_rows
    ]

    # Convert milliseconds to seconds
    time_limit = max(0.1, problem["time_limit"] / 1000)

    # Judge submission
    try:

        judge_result = judge_submission(
            source_code=source_code,
            testcases=testcases,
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

    # Validate testcase results
    valid_results = []
    total_execution_time = 0.0
    peak_memory_used = 0.0

    for result in judge_result.get("results", []):

        try:
            testcase_number = int(result["testcase"])
            execution_time = float(result.get("time", 0))
            memory_used = float(result.get("memory_used", 0))
            testcase_status = result["status"]

            if not 1 <= testcase_number <= len(testcase_rows):
                continue

            if execution_time < 0 or memory_used < 0:
                continue

            if testcase_status not in (
                "AC", "WA", "TLE", "MLE", "RE"
            ):
                continue

            testcase_id = testcase_rows[testcase_number - 1]["id"]

            valid_results.append({
                "testcase_id": testcase_id,
                "status": testcase_status,
                "execution_time": execution_time,
                "memory_used": memory_used
            })

            total_execution_time += execution_time
            peak_memory_used = max(
                peak_memory_used,
                memory_used
            )

        except (KeyError, TypeError, ValueError):
            continue

    # Save final submission and testcase results
    with get_connection() as conn:

        conn.execute("""
            UPDATE submissions
            SET status = ?,
                execution_time = ?,
                memory_used = ?
            WHERE id = ? AND user_id = ?
        """, (
            final_status,
            total_execution_time,
            peak_memory_used,
            submission_id,
            g.current_user["id"]
        ))

        for result in valid_results:

            conn.execute("""
                INSERT INTO submission_results (
                    submission_id,
                    testcase_id,
                    status,
                    execution_time,
                    memory_used
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                submission_id,
                result["testcase_id"],
                result["status"],
                result["execution_time"],
                result["memory_used"]
            ))

    return jsonify({
        "message": "Submission judged successfully",
        "submission": {
            "id": submission_id,
            "problem_id": problem_id,
            "language": language,
            "status": final_status,
            "execution_time": round(total_execution_time, 6),
            "memory_used": round(peak_memory_used, 3),
            "total_testcases": len(testcase_rows),
            "passed_testcases": sum(
                1 for r in valid_results
                if r["status"] == "AC"
            ),
            "result": judge_result
        }
    }), 201


# -----------------------------------------
# GET /submissions
# Get current user's submissions
# -----------------------------------------

@submissions_bp.route("/submissions", methods=["GET"])
@token_required
def get_submissions():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                id,
                problem_id,
                language,
                status,
                execution_time,
                memory_used,
                submitted_at
            FROM submissions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 50
        """, (g.current_user["id"],)).fetchall()

    submissions = []

    for row in rows:

        submissions.append({
            "id": row["id"],
            "problem_id": row["problem_id"],
            "language": row["language"],
            "status": row["status"],
            "execution_time": row["execution_time"],
            "memory_used": row["memory_used"],
            "submitted_at": row["submitted_at"]
        })

    return jsonify({
        "submissions": submissions,
        "count": len(submissions)
    }), 200


# -----------------------------------------
# GET /submissions/<id>
# Get submission details
# -----------------------------------------

@submissions_bp.route("/submissions/<int:submission_id>", methods=["GET"])
@token_required
def get_submission_detail(submission_id):

    with get_connection() as conn:

        submission = conn.execute("""
            SELECT
                id,
                user_id,
                problem_id,
                source_code,
                language,
                status,
                execution_time,
                memory_used,
                submitted_at
            FROM submissions
            WHERE id = ? AND user_id = ?
        """, (
            submission_id,
            g.current_user["id"]
        )).fetchone()

        if submission is None:
            return jsonify({
                "error": "Submission not found"
            }), 404

        results = conn.execute("""
            SELECT
                sr.id,
                sr.testcase_id,
                sr.status,
                sr.execution_time,
                sr.memory_used
            FROM submission_results sr
            WHERE sr.submission_id = ?
            ORDER BY sr.id ASC
        """, (submission_id,)).fetchall()

    testcase_results = []

    for row in results:

        testcase_results.append({
            "id": row["id"],
            "testcase_id": row["testcase_id"],
            "status": row["status"],
            "execution_time": row["execution_time"],
            "memory_used": row["memory_used"]
        })

    return jsonify({
        "submission": {
            "id": submission["id"],
            "problem_id": submission["problem_id"],
            "source_code": submission["source_code"],
            "language": submission["language"],
            "status": submission["status"],
            "execution_time": submission["execution_time"],
            "memory_used": submission["memory_used"],
            "submitted_at": submission["submitted_at"],
            "results": testcase_results,
            "total_testcases": len(testcase_results),
            "passed_testcases": sum(
                1 for r in testcase_results
                if r["status"] == "AC"
            )
        }
    }), 200
