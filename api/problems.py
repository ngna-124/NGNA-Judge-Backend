from flask import Blueprint, jsonify
from database.db import get_connection

problems_bp = Blueprint("problems", __name__)


# GET /api/problems
# Бүх бодлогын жагсаалт
@problems_bp.route("/problems", methods=["GET"])
def get_problems():

    with get_connection() as conn:

        problems = conn.execute("""
            SELECT
                id,
                title,
                description,
                input_description,
                output_description,
                time_limit,
                memory_limit,
                difficulty
            FROM problems
            ORDER BY id
        """).fetchall()

    return jsonify({
        "count": len(problems),
        "problems": [dict(problem) for problem in problems]
    })


# GET /api/problems/<problem_id>
# Бодлогын дэлгэрэнгүй мэдээлэл
@problems_bp.route("/problems/<int:problem_id>", methods=["GET"])
def get_problem(problem_id):

    with get_connection() as conn:

        problem = conn.execute("""
            SELECT
                id,
                title,
                description,
                input_description,
                output_description,
                time_limit,
                memory_limit,
                difficulty
            FROM problems
            WHERE id = ?
        """, (problem_id,)).fetchone()

        if problem is None:
            return jsonify({
                "error": "Problem not found"
            }), 404

        problem = dict(problem)

        # Testcases татах
        testcases = conn.execute("""
            SELECT
                id,
                input,
                expected_output
            FROM testcases
            WHERE problem_id = ?
            ORDER BY id
        """, (problem_id,)).fetchall()

    problem["samples"] = [
        dict(testcase) for testcase in testcases
    ]

    return jsonify(problem)