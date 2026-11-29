import sqlite3
import secrets
import string
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_connection

auth_bp = Blueprint("auth", __name__)

def generate_random_password(length=8):
    """Системээс санамсаргүй нууц үг автоматаар үүсгэх функц"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for i in range(length))

@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON мэдээлэл шаардлагатай"}), 400

    email = data.get("email", "").strip().lower()
    username = data.get("username", "").strip()

    if not email or not username:
        return jsonify({"error": "Имэйл болон хэрэглэгчийн нэрээ оруулна уу"}), 400

# 1. @gmail.com төгсгөлтэй эсэхийг шалгах
    if not email.endswith("@gmail.com"):
        return jsonify({"error": "Зөвхөн @gmail.com хаягтай имэйлээр бүртгүүлэх боломжтой"}), 400

# 2. Системээс автоматаар нууц үг зохиох
    raw_password = generate_random_password(8)
    password_hash = generate_password_hash(raw_password)

    try:
        with get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO users (username, email, password_hash)
                VALUES (?, ?, ?)
            """, (username, email, password_hash))
            conn.commit()
            user_id = cursor.lastrowid

        return jsonify({
            "message": "Амжилттай бүртгэгдлээ!",
            "generated_password": raw_password,  # Хэрэглэгчид анх удаа харуулах нууц үг
            "user": {
                "id": user_id,
                "username": username,
                "email": email,
                "score": 0,
                "role": "user"
            }
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Энэ имэйл эсвэл хэрэглэгчийн нэр аль хэдийн бүртгэгдсэн байна"}), 409


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON мэдээлэл шаардлагатай"}), 400

    identifier = data.get("identifier", "").strip() # username эсвэл email байж болно
    password = data.get("password", "").strip()

    if not identifier or not password:
        return jsonify({"error": "Нэвтрэх нэр/имэйл болон нууц үгээ оруулна уу"}), 400

    with get_connection() as conn:
        user = conn.execute("""
            SELECT id, username, email, password_hash, score, role
            FROM users
            WHERE username = ? OR email = ?
        """, (identifier, identifier)).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Хэрэглэгчийн нэр/имэйл эсвэл нууц үг буруу байна"}), 401

    return jsonify({
        "message": "Амжилттай нэвтэрлээ",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "score": user["score"],
            "role": user["role"]
        }
    }), 200