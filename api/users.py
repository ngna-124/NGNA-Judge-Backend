import os
import sqlite3
import jwt

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

from flask import Blueprint, request, jsonify
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database.db import get_connection

load_dotenv()

users_bp = Blueprint("users", __name__)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")


# =========================
# REGISTER API
# =========================

@users_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    password_hash = generate_password_hash(password)

    try:
        with get_connection() as conn:
            cursor = conn.cursor() if hasattr(conn, "cursor") else conn
            cursor.execute("""
                INSERT INTO users
                (username, email, password_hash)
                VALUES (?, ?, ?)
            """, (username, email, password_hash))
            user_id = cursor.lastrowid
            if hasattr(conn, "commit"):
                conn.commit()

        return jsonify({
            "message": "Registration successful",
            "user": {
                "id": user_id,
                "username": username,
                "email": email
            }
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Username or email already exists"}), 409


# =========================
# LOGIN API
# =========================

@users_bp.route("/login", methods=["POST"])
def login():
    if not JWT_SECRET_KEY:
        return jsonify({"error": "JWT secret is not configured"}), 500

    data = request.get_json(silent=True) or {}

    identifier = data.get("identifier", "").strip()
    password = data.get("password", "")

    if not identifier or not password:
        return jsonify({"error": "Username/email and password are required"}), 400

    with get_connection() as conn:
        row = conn.execute("""
            SELECT id, username, email, password_hash, score, role
            FROM users
            WHERE username = ? OR email = ?
        """, (identifier, identifier.lower())).fetchone()

    if row is None or not check_password_hash(row["password_hash"], password):
        return jsonify({"error": "Invalid username/email or password"}), 401

    # sqlite3.Row объектыг Python dict руу хөрвүүлж алдааг бүрмөсөн арилгана
    user = dict(row)

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "iat": now,
        "exp": now + timedelta(hours=24)
    }

    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm="HS256")

    return jsonify({
        "message": "Login successful",
        "token": token,
        "token_type": "Bearer",
        "expires_in": 86400,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "score": user.get("score", 0),
            "role": user.get("role", "user")
        }
    }), 200


# =========================
# GET USERS / LEADERBOARD API
# =========================

@users_bp.route("/users", methods=["GET"])
def get_users_leaderboard():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT u.id, u.username, 
                   COALESCE(SUM(best_scores.max_score_per_problem), 0) AS score
            FROM users u
            LEFT JOIN (
                SELECT user_id, problem_id, MAX(total_score) AS max_score_per_problem
                FROM submissions
                GROUP BY user_id, problem_id
            ) best_scores ON u.id = best_scores.user_id
            GROUP BY u.id, u.username
            ORDER BY score DESC
        """).fetchall()

    users = [dict(row) for row in rows]
    return jsonify(users), 200
