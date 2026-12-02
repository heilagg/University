# Lab 11 - Secure infrastructure for a microservice

App: copy of the Lab 10 Flask service (`app/`), extended with a PostgreSQL
health check. Deployed with Docker Compose on a single Docker host.

## 1. Architecture

```
            Internet
               |
               | HTTPS :8443 (only published port)
               v
  +---------- edge network (DMZ) ----------+
  |   nginx  (reverse proxy, TLS)          |
  +-------------------|--------------------+
                      | HTTP :8000
  +---------- backend network (internal) --+
  |   app  (Flask + gunicorn, non-root)    |
  +-------------------|--------------------+
                      | PostgreSQL :5432
  +---------- data network (internal) -----+
  |   db  (PostgreSQL)                     |
  +----------------------------------------+
```

## 2. Components

| Component | Image (base)              | Networks       | Published ports |
|-----------|---------------------------|----------------|-----------------|
| nginx     | nginx-unprivileged:alpine | edge, backend  | 8443 (HTTPS)    |
| app       | python:3.12-slim (multi-stage) | backend, data | none        |
| db        | postgres:16-alpine        | data           | none            |

Runtime: Docker Engine on one host (for the lab - Docker Desktop on macOS,
which runs containers inside a Linux VM).

## 3. Allowed traffic (everything else is denied)

| From     | To    | Port | Why                         |
|----------|-------|------|-----------------------------|
| Internet | nginx | 8443 | the only entry point        |
| nginx    | app   | 8000 | proxy requests to the app   |
| app      | db    | 5432 | app reads/writes data       |

Denied by design: Internet -> app, Internet -> db, nginx -> db,
app -> Internet, db -> Internet (backend and data are internal networks
without outbound access).

## 4. Trust zones and Zero Trust

- Network position does not grant trust: the app still requires an API key,
  the DB still requires a password.
- The app connects to the DB as a separate non-superuser role (`lab11_app`).
- Secrets (API key, DB password) are Docker secrets mounted as files in
  `/run/secrets/`, each container gets only the secrets it needs.
- No secrets in images, in git or in plain environment variables.



## 5. Host and OS hardening

Lab environment: Docker Desktop on macOS. Containers run in a Linux VM
managed by Docker Desktop, so the VM itself is not hardened by hand.
Verified on this host: default seccomp profile is active (not disabled
in compose), cgroups v2 are used for resource limits.

For a real Linux server the plan would be:

OS
- minimal install (no GUI, no unused packages and services)
- automatic security updates (unattended-upgrades / dnf-automatic)
- SSH: key-only auth, `PermitRootLogin no`, `PasswordAuthentication no`
- firewall default deny inbound; allow 443 from anywhere and 22 only
  from the admin IP
- auditd rules for the Docker daemon, `/etc/docker`, `/var/lib/docker`

Docker daemon (`/etc/docker/daemon.json`)
```json
{
  "icc": false,
  "userns-remap": "default",
  "no-new-privileges": true,
  "live-restore": true,
  "log-driver": "json-file",
  "log-opts": { "max-size": "10m", "max-file": "3" }
}
```
- `userns-remap` - root inside a container is mapped to an unprivileged
  user on the host
- `icc: false` - no traffic between containers on the default bridge
- `no-new-privileges` - set as a default for every container
- the Docker API is never exposed over TCP; only admins are in the
  `docker` group (membership there is effectively root)
- host checked with docker-bench-security (CIS Docker Benchmark)



## 6. Build and run

```bash
mkdir -p secrets && chmod 700 secrets
openssl rand -hex 32 > secrets/app_api_key
openssl rand -hex 32 > secrets/db_password
openssl rand -hex 32 > secrets/db_admin_password
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
  -days 30 -keyout secrets/tls.key -out secrets/tls.crt \
  -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
chmod 644 secrets/*
docker compose up -d --build
```

## 7. Verification

| Check | Result |
|-------|--------|
| HTTPS with real certificate check (`curl --cacert`) | 200 |
| `/secure` without key / with key | 403 / 200 |
| `/health` from outside | 404 (internal only) |
| `/health` from inside the app (app -> db as `lab11_app`) | `db: up` |
| 30 fast requests | first 11 pass, then 429 (rate limit) |
| POST request | 403 (only GET allowed) |
| nginx -> db | `bad address 'db'` (different networks) |
| app -> Internet | name resolution failure (internal network) |
| write to `/app` in the app container | `Read-only file system` |
| app user / setuid files in the image | uid 10001 / none |

## 8. Security measures mapped to Lecture 11

| Measure in Lab 11 | Lecture 11 topic |
|-------------------|------------------|
| Host hardening plan, seccomp, cgroups limits (`mem_limit`, `cpus`, `pids_limit`) | OS hardening |
| `python:3.12-slim`, multi-stage build, no pip cache, setuid/setgid bits removed | Security of images: minimal image, multi-stage |
| Non-root users (10001, 101, 70), code owned by root | Security of images: non-root process |
| `read_only: true` + small `tmpfs` | Security of images: unmodifiable file system |
| `cap_drop: ALL`,