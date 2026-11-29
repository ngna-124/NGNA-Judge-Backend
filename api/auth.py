import sqlite3
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_connection

auth_bp = Blueprint("auth", __name__)

# POST /api/auth/register
# Шинэ хэрэглэгч бүртгэх
@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON мэдээлэл шаардлагатай"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    if not username or not password:
        return jsonify({"error": "Хэрэглэгчийн нэр болон нууц үгийг бөглөнө үү"}), 400

    if len(username) < 3 or len(password) < 4:
        return jsonify({"error": "Нэр 3-аас, нууц үг 4-өөс дээш тэмдэгттэй байх ёстой"}), 400

    password_hash = generate_password_hash(password)

    try:
        with get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO users (username, password_hash)
                VALUES (?, ?)
            """, (username, password_hash))
            conn.commit()
            user_id = cursor.lastrowid

        return jsonify({
            "message": "Амжилттай бүртгэгдлээ",
            "user": {
                "id": user_id,
                "username": username,
                "score": 0,
                "role": "user"
            }
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Энэ хэрэглэгчийн нэр бүртгэлтэй байна"}), 409


# POST /api/auth/login
# Системд нэвтрэх
@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON мэдээлэл шаардлагатай"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    if not username or not password:
        return jsonify({"error": "Хэрэглэгчийн нэр болон нууц үгээ оруулна уу"}), 400

    with get_connection() as conn:
        user = conn.execute("""
            SELECT id, username, password_hash, score, role
            FROM users
            WHERE username = ?
        """, (username,)).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Хэрэглэгчийн нэр эсвэл нууц үг буруу байна"}), 401

    return jsonify({
        "message": "Амжилттай нэвтэрлээ",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "score": user["score"],
            "role": user["role"]
        }
    }), 200