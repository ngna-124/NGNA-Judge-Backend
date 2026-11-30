import os
from flask import Blueprint, request, jsonify, g
from middleware.auth import token_required
from database.db import get_connection
from engine.judge import judge_submission

submissions_bp = Blueprint("submissions", __name__)

@submissions_bp.route("/submissions", methods=["POST"])
@token_required
def create_submission():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body is required"}), 400

    problem_id = data.get("problem_id")
    source_code = data.get("source_code")
    language = data.get("language", "cpp20")
    user_id = g.current_user["id"]  # Token-оос хэрэглэгчийн ID-г авах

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

    if language not in ("cpp", "cpp20"):
        return jsonify({"error": "Currently only C++ is supported"}), 400

    # 1. Баазаас бодлогын мэдээлэл болон subtask, тест кэйсүүдийг холбож татах
    with get_connection() as conn:
        problem = conn.execute("""
            SELECT id, time_limit, memory_limit
            FROM problems
            WHERE id = ?
        """, (problem_id,)).fetchone()

        if problem is None:
            return jsonify({"error": "Problem not found"}), 404

        # Subtask-уудыг татах
        subtasks_rows = conn.execute("""
            SELECT id, name, points
            FROM subtasks
            WHERE problem_id = ?
        """, (problem_id,)).fetchall()

        if not subtasks_rows:
            return jsonify({"error": "No subtasks found for this problem"}), 500

        subtasks_list = []
        total_max_score = 0

        for st in subtasks_rows:
            st_id = st["id"]
            st_name = st["name"]
            st_points = st["points"]
            total_max_score += st_points

            # Testcases-ийг subtask_id болон 'input' баганаар татах
            tc_rows = conn.execute("""
                SELECT input, expected_output
                FROM testcases
                WHERE subtask_id = ?
            """, (st_id,)).fetchall()

            testcases_for_st = [
                {
                    "input": tc["input"],
                    "output": tc["expected_output"]
                }
                for tc in tc_rows
            ]

            subtasks_list.append({
                "subtask_id": st_id,
                "name": st_name,
                "points": st_points,
                "testcases": testcases_for_st
            })

        # Эхлээд submission хүснэгтэд Pending төлөвөөр бүртгэх
        cursor = conn.execute("""
            INSERT INTO submissions (
                user_id, problem_id, source_code, language, status, total_score, max_score
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, problem_id, source_code, language, "Pending", 0, total_max_score))
        
        submission_id = cursor.lastrowid
        conn.commit()

    # 2. Judge моторыг ажиллуулах
    try:
        judge_result = judge_submission(
            source_code=source_code,
            subtasks=subtasks_list,
            time_limit=problem["time_limit"],
            memory_limit_mb=problem["memory_limit"]
        )

        if not isinstance(judge_result, dict):
            raise ValueError("Invalid judge result")

    except Exception as e:
        judge_result = {
            "status": "RE",
            "message": f"Internal judging error: {str(e)}",
            "total_score": 0,
            "max_score": total_max_score,
            "total_execution_time": 0.0,
            "memory_used": 0.0,
            "subtask_results": []
        }

    final_status = judge_result.get("status", "RE")
    total_score = judge_result.get("total_score", 0)
    max_score = judge_result.get("max_score", total_max_score)
    total_execution_time = judge_result.get("total_execution_time", 0.0)
    peak_memory_used = judge_result.get("memory_used", 0.0)
    subtask_results = judge_result.get("subtask_results", [])
    message = judge_result.get("message", "")

    # 3. Үр дүнг базад хадгалах
    with get_connection() as conn:
        conn.execute("""
            UPDATE submissions
            SET status = ?, total_score = ?, max_score = ?, execution_time = ?, memory_used = ?, message = ?, results = ?
            WHERE id = ? AND user_id = ?
        """, (
            final_status,
            total_score,
            max_score,
            total_execution_time,
            peak_memory_used,
            message,
            str(subtask_results),
            submission_id,
            user_id
        ))

        # Subtask үр дүнг submission_subtasks хүснэгт рүү бичих
        for st_res in subtask_results:
            conn.execute("""
                INSERT INTO submission_subtasks (
                    submission_id, subtask_id, status, earned_points
                )
                VALUES (?, ?, ?, ?)
            """, (
                submission_id,
                st_res["subtask_id"],
                st_res["status"],
                st_res["earned_points"]
            ))

        conn.commit()

    return jsonify({
        "message": "Submission judged successfully with Testcases",
        "submission": {
            "id": submission_id,
            "problem_id": problem_id,
            "language": language,
            "status": final_status,
            "total_score": total_score,
            "max_score": max_score,
            "execution_time": round(total_execution_time, 6),
            "memory_used": round(peak_memory_used, 3),
            "subtask_results": subtask_results
        }
    }), 201


@submissions_bp.route("/submissions", methods=["GET"])
@token_required
def get_submissions():
    user_id = g.current_user["id"]
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, problem_id, language, status, total_score, max_score, execution_time, memory_used, submitted_at
            FROM submissions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 50
        """, (user_id,)).fetchall()

    submissions = [dict(row) for row in rows]
    return jsonify({"submissions": submissions, "count": len(submissions)}), 200
