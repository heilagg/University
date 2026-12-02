"""
Lab 11 app - Flask service behind nginx, talks to PostgreSQL on an isolated network.
Secrets are never hardcoded: read from VAR or from a file given in VAR_FILE.
"""
import hmac
import os

import psycopg
from flask import Flask, jsonify, request

app = Flask(__name__)


def read_secret(name):
    value = os.environ.get(name)
    if value:
        return value.strip()
    path = os.environ.get(f"{name}_FILE")
    if not path:
        return None
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def db_connect():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "lab11"),
        user=os.environ.get("DB_USER", "lab11_app"),
        password=read_secret("DB_PASSWORD"),
        connect_timeout=3,
    )


@app.route("/")
def home():
    return "Lab 11 app is running. Call /secure with header X-API-Key."


@app.route("/health")
def health():
    try:
        with db_connect() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="ok", db="up")
    except psycopg.Error:
        return jsonify(status="degraded", db="down"), 503


@app.route("/secure")
def secure():
    expected = read_secret("APP_API_KEY")
    if not expected:
        return jsonify(error="server secret is not configured"), 500
    provided = request.headers.get("X-API-Key", "")
    if not hmac.compare_digest(provided.encode(), expected.encode()):
        return jsonify(error="forbidden"), 403
    return jsonify(message="access granted - the secret matched")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)