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

        if not JWT_SECRET_KEY:
            return jsonify({
                "error": "JWT secret is not configured"
            }), 500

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