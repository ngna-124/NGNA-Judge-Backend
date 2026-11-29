from flask import Flask, jsonify, g
from flask_cors import CORS
from middleware.auth import token_required
from api.submissions import submissions_bp
from api.problems import problems_bp
from api.users import users_bp
from api.auth import auth_bp  # <-- Шинээр нэмэгдсэн
from database.db import init_db

app = Flask(__name__)
CORS(app)  # CORS дэмжлэгийг идэвхжүүлэх

# Database initialization
init_db()

# Register API routes
app.register_blueprint(problems_bp, url_prefix="/api")
app.register_blueprint(users_bp, url_prefix="/api")
app.register_blueprint(submissions_bp, url_prefix="/api")
app.register_blueprint(auth_bp, url_prefix="/api")  # <-- Шинээр бүртгэсэн


@app.route("/")
def home():
    return jsonify({
        "service": "NGNA Judge Backend",
        "status": "healthy"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok"
    })

@app.route("/api/me", methods=["GET"])
@token_required
def me():
    return jsonify({
        "message": "Authentication successful",
        "user": g.current_user
    }), 200

if __name__ == "__main__":
    app.run(debug=True)