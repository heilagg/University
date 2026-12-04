# Lab 12 - Observability and runtime defense

Based on the Lab 11 stack (nginx -> app -> PostgreSQL with network segmentation
and container hardening). Lab 12 adds a WAF in front of the app and a
monitoring system for logs and metrics.

## 1. Architecture

```
Internet
   | HTTPS :8443
   v
nginx (TLS, rate limit, only GET)          network: edge + front
   |
   v
WAF: ModSecurity + OWASP CRS               network: front + backend
   |
   v
app (Flask, /metrics, /health/*)           network: backend + data
   |
   v
db (PostgreSQL)                            network: data

Monitoring (network: monitoring, internal):
  Prometheus  <- scrapes app:8000/metrics (also in backend)
  Alloy       -> reads logs of lab12 containers -> Loki
  Grafana     <- Prometheus + Loki, published only on 127.0.0.1:3300
```

nginx is not in the backend network, so it cannot reach the app directly:
every request has to pass through the WAF.

## 2. Lab tasks and how they are done

| Task | Implementation |
|------|----------------|
| Collect logs/metrics | App exposes Prometheus metrics (`app_http_requests_total`, `app_http_request_duration_seconds`). Prometheus scrapes them. Alloy collects stdout logs of all lab12 containers and sends them to Loki |
| Visualization | Grafana dashboard `Lab 12 - Runtime defense`, provisioned from `monitoring/grafana/lab12-dashboard.json` |
| WAF before the service | `owasp/modsecurity-crs:nginx-alpine`, rule engine On, paranoia level 1, anomaly threshold 5 |
| Test XSS / SQLi | see section 4 |

## 3. Health checks and metrics

- `/health/liveness` - process is alive
- `/health/readiness` - app can reach the database
- `/metrics` - Prometheus format, multiprocess mode for gunicorn workers

All three are internal only: nginx returns 404 for them from outside.
The `endpoint` label uses the route template, not the raw path, so random
URLs cannot create unlimited metric series.

## 4. WAF test: before and after

| Request | Without WAF | With WAF |
|---------|-------------|----------|
| `/?q=hello` | 200 | 200 |
| `/?id=1' OR '1'='1` (SQLi) | 200 | 403 |
| `/?q=<script>alert(1)</script>` (XSS) | 200 | 403 |
| `/secure` with valid key | 200 | 200 (no false positive) |

CRS rules that fired: 942100 (SQL injection via libinjection),
941100 / 941110 / 941160 / 941390 (XSS), 949110 (inbound anomaly score
exceeded, request blocked).

Other checks: nginx -> app directly fails (`bad address`), WAF runs as
uid 101, `/metrics` and `/health/*` return 404 from outside.

## 5. Dashboard

![Grafana dashboard](screenshots/grafana-dashboard.png)

SQLi and XSS do not appear in the app metrics at all: they were stopped by
the WAF and never reached the app. They are visible only in the WAF and
nginx logs. Wrong API keys reach the app and show up as `/secure` 403.

## 6. Security of the monitoring stack

- Prometheus, Loki, Alloy: internal network, no published ports, no Internet
- Grafana: only on 127.0.0.1, admin password from a Docker secret, sign-up,
  anonymous access, telemetry and update checks disabled
- Dashboard and data sources are provisioned from files in git,
  UI changes are disabled
- Loki usage reporting disabled (no unneeded egress)
- All monitoring containers: `cap_drop: ALL`, `no-new-privileges`,
  read-only root FS, memory/CPU/PID limits
- Alloy collects logs only from containers of the `lab12` project
- No secrets in logs: nginx does not log request headers (API key)

## 7. Trade-offs

- The ModSecurity CRS image has no read-only variant, so the WAF runs with
  a writable root FS (still non-root, no capabilities, no-new-privileges).
- Alloy needs the Docker socket to read logs, which is root-equivalent.
  It is mounted read-only, Alloy has no Internet and no ports. In
  production a docker-socket-proxy would allow only log reads.
- Image tags like `nginx-alpine` should be pinned by digest in production.

## 8. Mapping to Lecture 12

| Measure | Lecture 12 topic |
|---------|------------------|
| `/health/liveness`, `/health/readiness` | Liveness and readiness probes |
| `/metrics` + Prometheus | Metrics registry, scraper, time series DB |
| Logs only to stdout, Alloy -> Loki | Journals: log watcher, journals database |
| Grafana dashboard | Visualization tool |
| Failed key attempts, WAF blocks on the dashboard | Security monitoring (CIA: suspicious behaviour) |
| ModSecurity + OWASP CRS (negative model) | WAF, ingress protection |
| nginx: only 8443, only GET, debug info hidden | Ingress: control ports, protocols, endpoints |
| Internal networks without Internet for app, db, monitoring | Egress protection (C2, SSRF) |
| Generic 403 page, details only in WAF logs | Error handling, false positives via logs |

## 9. Run

```bash
docker compose -p lab11 down   # Lab 11 uses the same port
docker compose up -d --build
```

Grafana: http://localhost:3300, user `admin`,
password in `secrets/grafana_admin_password`.
