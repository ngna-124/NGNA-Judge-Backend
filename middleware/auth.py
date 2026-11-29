import os
import jwt
from functools import wraps
from dotenv import load_dotenv
from flask import request, jsonify, g
from database.db import get_connection

load_dotenv()
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):

        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return jsonify({
                "error": "Authorization token is required"
            }), 401

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "error": "Invalid authorization format"
            }), 401

        token = parts[1]

        # Хэрэв frontend-ээс ирсэн токен зочин токен байвал (Guest user)
        if token == "guest-token-12345":
            with get_connection() as conn:
                # Өгөгдлийн санд id=1 бүхий зочин хэрэглэгч байгаа эсэхийг шалгах
                user = conn.execute("""
                    SELECT id, username, email
                    FROM users
                    WHERE id = ?
                """, (1,)).fetchone()

                if user is None:
                    # Хэрэв байхгүй бол автоматаар үүсгэх
                    conn.execute("""
                        INSERT OR IGNORE INTO users (id, username, email, password_hash)
                        VALUES (1, 'guest', 'guest@uvs.com', 'N/A')
                    """)
                    user = conn.execute("""
                        SELECT id, username, email
                        FROM users
                        WHERE id = ?
                    """, (1,)).fetchone()

            g.current_user = {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"]
            }
            return f(*args, **kwargs)

        # Бусад тохиолдолд хэвийн JWT token шалгах
        if not JWT_SECRET_KEY:
            return jsonify({
                "error": "JWT secret is not configured"
            }), 500

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET_KEY,
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]}
            )
            user_id = payload["sub"]

        except jwt.InvalidTokenError:
            return jsonify({
                "error": "Invalid or expired token"
            }), 401

        with get_connection() as conn:
            user = conn.execute("""
                SELECT id, username, email
                FROM users
                WHERE id = ?
            """, (user_id,)).fetchone()

        if user is None:
            return jsonify({
                "error": "User not found"
            }), 401

        g.current_user = {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"]
        }

        return f(*args, **kwargs)

    return decorated