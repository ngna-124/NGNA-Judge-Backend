from flask import Blueprint, jsonify

problems_bp = Blueprint("problems", __name__)

problems = [
    {
        "id": 10001,
        "title": "Хоёр тооны нийлбэр",
        "time_limit": 2,
        "memory_limit": 256,
        "difficulty": "Easy"
    },
    {
        "id": 10002,
        "title": "Хамгийн их ерөнхий хуваагч",
        "time_limit": 2,
        "memory_limit": 512,
        "difficulty": "Easy"
    }
]

@problems_bp.route("/", methods=["GET"])
def get_problems():
    return jsonify(problems)
