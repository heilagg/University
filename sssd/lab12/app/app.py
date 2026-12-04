"""
Lab 12 app - Flask service behind nginx + WAF, talks to PostgreSQL.
Exposes health checks and Prometheus metrics (internal network only).
"""
import hmac
import os
import time

MULTIPROC_DIR = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
if MULTIPROC_DIR:
    os.makedirs(MULTIPROC_DIR, exist_ok=True)

import psycopg
from flask import Flask, Response, g, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
    multiprocess,
)

app = Flask(__name__)

REQUESTS = Counter(
    "app_http_requests_total",
    "HTTP requests handled by the app",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "app_http_request_duration_seconds",
    "Request latency in seconds",
    ["endpoint"],
)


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


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record_metrics(response):
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
    if hasattr(g, "start"):
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
    return response


@app.route("/")
def home():
    return "Lab 12 app is running. Call /secure with header X-API-Key."


@app.route("/health/liveness")
def liveness():
    return jsonify(status="alive")


@app.route("/health/readiness")
def readiness():
    try:
        with db_connect() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="ready", db="up")
    except psycopg.Error:
        return jsonify(status="not ready", db="down"), 503


@app.route("/metrics")
def metrics():
    if MULTIPROC_DIR:
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
    else:
        registry = REGISTRY
    return Response(generate_latest(registry), mimetype=CONTENT_TYPE_LATEST)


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