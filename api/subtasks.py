from flask import Blueprint, request, jsonify
from database.db import get_db

subtasks_bp = Blueprint("subtasks", __name__)

# Тухайн бодлогын subtask болон тестүүдийг авах
@subtasks_bp.route("/problems/<int:problem_id>/subtasks", methods=["GET"])
def get_subtasks(problem_id):
    db = get_db()
    # SQL query эсвэл өгөгдлийн сангийн логикоо энд бичих
    # Жишээ буцаах утга:
    return jsonify({
        "problem_id": problem_id,
        "subtasks": []
    }), 200

# Subtask нэмэх (Админ хэсэгт)
@subtasks_bp.route("/problems/<int:problem_id>/subtasks", methods=["POST"])
def add_subtask(problem_id):
    data = request.get_json()
    # Subtask болон оноог database рүү хадгалах логик
    return jsonify({
        "message": "Subtask successfully added",
        "data": data
    }), 201
