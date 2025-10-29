from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import psycopg2
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app, origins=[os.getenv("FRONT_ORIGIN", "*")])

DATABASE_URL = os.getenv("DATABASE_URL")

def get_conn():
    return psycopg2.connect(DATABASE_URL, sslmode="require")

@app.route("/health")
def health():
    return jsonify(ok=True, ts=os.times())

@app.route("/auth/register", methods=["POST"])
def register():
    data = request.json
    email = data.get("email")
    password = data.get("password")
    username = data.get("username")
    if not email or not password:
        return jsonify(error="missing_fields"), 400

    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE, username TEXT, password TEXT)")
        cur.execute("INSERT INTO users (email, username, password) VALUES (%s, %s, %s)", 
                    (email, username, generate_password_hash(password)))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify(ok=True)
    except Exception as e:
        print(e)
        return jsonify(error="server_error"), 500

@app.route("/auth/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT password FROM users WHERE email=%s", (email,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    if not user or not check_password_hash(user[0], password):
        return jsonify(error="invalid_credentials"), 401
    return jsonify(ok=True)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
