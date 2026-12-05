# 2. Security policies and standards - TechMarket

## 2.1 Document types

| Type | What it says | Mandatory | Example |
|------|--------------|-----------|---------|
| Policy | WHAT the company requires | Yes | "All staff accounts use MFA" |
| Standard | Mandatory technical baseline | Yes | "TLS 1.2 or higher, passwords hashed with Argon2id" |
| Procedure | HOW to do a task, step by step | Yes | "How to grant access to a new employee" |
| Guideline | Recommended good practice | No | "Use a password manager" |

Governance:

- Policies are approved by executive management and owned by the CISO.
- All documents are reviewed at least once a year and after every major incident.
- Every employee confirms they have read the policies when hired and once a year.
- An exception to a standard needs a written request, a risk assessment by the AppSec team, approval by the CISO and an expiry date (maximum 6 months).
- Violations are handled by HR together with the CISO.

## 2.2 Roles and responsibilities

| Role | In TechMarket | Responsibility |
|------|---------------|----------------|
| Executive management | CEO | Approves risk strategy and budget |
| CISO | Head of Security | Owns policies, reports risks to management |
| AppSec team | AppSec Lead | Threat modeling, secure code review, security requirements |
| Software architects | Tech Lead | Secure architecture, trust boundaries |
| Developers | Backend team | Secure code, fixing vulnerabilities |
| QA / security testers | QA + Offensive validation | Security tests, validation of fixes |
| DevOps / SRE | DevSecOps Lead, SRE | CI/CD gates, secrets, infrastructure hardening |
| SOC / incident response | On-call engineer + CISO | Detection, investigation, response |
| Product owner | Product Owner | Prioritizes risk remediation, owns customer data |

## 2.3 Policies

### P1. Information security policy (top-level)

Policy: TechMarket protects the confidentiality, integrity and availability
of customer data and its systems. Security is part of every stage of the
software development lifecycle. Everything not explicitly allowed is denied.

Standards:
- Every system is listed in the application inventory with an owner and a criticality level.
- Every High system has a threat model reviewed once a year.
- Security requirements are defined for every new feature before development.

### P2. Authentication and authorization

Policy: every user and every service proves its identity; access is granted
by the principle of least privilege and checked on the server for every
request.

Standards:
- Customer passwords: minimum 12 characters, checked against a list of leaked passwords, hashed with Argon2id (implemented).
- MFA is mandatory for all staff accounts, admin panel, VPN, GitHub, cloud console, Keycloak admin, Grafana.
- Admin panel and internal tools are reachable only through VPN.
- API tokens: JWT access token at most 15 minutes, refresh token at most 1 day (implemented).
- Authorization is checked on the server for every object (protection against IDOR / BOLA).
- Login endpoints are rate-limited; accounts are temporarily locked after 10 failed attempts.
- No shared accounts. Service accounts have only the permissions they need.

Procedure (joiner / mover / leaver):
1. Joiner: the manager requests access through a ticket listing systems and roles; the system owner approves; access is granted through Keycloak groups.
2. Mover: old access is removed before new access is granted.
3. Leaver: all access is revoked on the last working day; shared secrets the person knew are rotated.
4. Every quarter system owners review who has access and remove what is not needed.

Guideline: use a password manager; never reuse the work password elsewhere.

### P3. Data classification and protection

Policy: all data is classified (Public, Internal, Confidential, Personal) and
protected according to its class. Personal data is processed according to
the Law of the Republic of Kazakhstan "On personal data and its protection".

Standards:
- Collect only the personal data needed for the order (data minimization).
- Personal and Confidential data: encrypted in transit and at rest, access only by role, every access to bulk data is logged.
- Personal data is never used in test environments; use generated test data (`seed_demo`).
- Personal data and secrets are never written to logs.
- Third parties receive only the fields they need (the delivery partner gets name, phone and address, not order history).
- Customer data is deleted or anonymized 3 years after the last order, or on the customer's request.

### P4. Encryption and key management

Policy: data is encrypted in transit and at rest; keys are managed centrally
and never stored in code.

Standards:
- External traffic: TLS 1.2 or 1.3 only, HSTS enabled (implemented in Lab 11).
- Internal traffic between services: TLS or mTLS for anything that leaves an isolated network.
- Databases and backups: encryption at rest (AES-256).
- Passwords: Argon2id. MD5, SHA-1 and unsalted hashes are forbidden for passwords.
- Secrets (Django `SECRET_KEY`, JWT keys, DB passwords, API keys) are stored only in Vault or in CI secret storage, never in Git (checked by gitleaks).
- Keys are rotated at least once a year, and immediately after a suspected leak or when an employee with access leaves.
- Use only standard crypto libraries; writing our own cryptography is forbidden.

### P5. Secure software development (SSDLC) and secure API design

Policy: security activities are built into every phase of development:
requirements, design, coding, testing, release and operations.

Standards:
- Requirements: every feature with personal data or payments has security requirements and abuse cases.
- Design: threat model (STRIDE) for new services and big changes (exists in `docs/THREAT_MODEL.md`).
- Code: OWASP Top 10 and OWASP API Security Top 10 are the coding baseline; all input is validated on the server, output is escaped, database access only through the ORM or parameterized queries.
- Review: every change goes through a pull request with at least one review; security-sensitive code needs review from CODEOWNERS (implemented).
- CI gates (implemented): secret scanning (gitleaks), SAST (Bandit, Semgrep), SCA (pip-audit, Dependabot). A High or Critical finding blocks the merge.
- Release: `DEBUG=False`, no debug endpoints, security headers, error pages without stack traces.
- APIs: authentication on every endpoint except the public catalog, object-level authorization, pagination and rate limits, only explicitly allowed fields can be changed (no mass assignment), API versioning.

### P6. Logging and monitoring

Policy: security-relevant events are logged centrally and monitored so that
incidents are detected quickly.

Standards:
- Events to log: logins and failed logins, password resets, permission changes, admin actions, access denied (403), WAF blocks, payment events, changes of configuration.
- Applications log only to stdout in a structured format; logs are collected centrally (implemented in Lab 12: Alloy, Loki, Grafana).
- Logs are kept for 90 days, security logs for 1 year; only the SOC and SRE can read them; nobody can delete them from the application servers.
- Alerts: brute force (many 401/403 from one IP), spike of WAF blocks, admin login from a new country, errors 5xx, service down (liveness/readiness).
- Clocks of all servers are synchronized (NTP), so events can be correlated.

### P7. Vulnerability management

Policy: vulnerabilities are found, prioritized by risk and fixed within
defined deadlines.

Standards (remediation deadlines by severity, CVSS):

| Severity | Fix deadline for Internet-exposed systems | Other systems |
|----------|-------------------------------------------|---------------|
| Critical | 48 hours (or a WAF virtual patch within 24 hours) | 7 days |
| High | 7 days | 30 days |
| Medium | 30 days | 90 days |
| Low | next planned release | next planned release |

- Sources: CI scanners, Dependabot, container image scans (Trivy), yearly penetration test, bug reports from customers.
- Every vulnerability gets a ticket with an owner and a deadline.
- A risk acceptance instead of a fix needs CISO approval and an expiry date.
- Procedure for responsible disclosure: a `security.txt` file and a security@ mailbox; reply to the reporter within 3 working days.

### P8. Dependencies and third parties

Policy: third-party code and services are trusted only after review and are
monitored continuously.

Standards:
- Python dependencies are pinned to exact versions in `requirements.txt` (implemented); Dependabot proposes updates (implemented).
- New dependencies are checked for maintenance activity, license and known vulnerabilities before adding.
- GitHub Actions are pinned to a commit SHA, not to a moving tag.
- Docker base images are minimal and pinned by digest in production.
- Every SaaS provider that receives personal data (payment gateway, delivery partner, email, helpdesk) has a contract with a data processing agreement and is reviewed once a year.

### P9. Cloud and infrastructure security

Policy: infrastructure is hardened, segmented and managed as code.

Standards (based on Lab 11 and Lab 12):
- Only the reverse proxy / WAF is exposed to the Internet; application, database, Vault, monitoring are in internal networks.
- Containers run as non-root, read-only root filesystem, `cap_drop: ALL`, `no-new-privileges`, CPU/memory/PID limits.
- Images: multi-stage builds, minimal base images, no setuid binaries, scanned before deploy.
- Hosts: automatic security updates, SSH with keys only, no root login, firewall deny by default.
- Egress: internal services have no outbound Internet; only allow-listed external APIs (payment, delivery, email).
- Configuration only through Git and CI (infrastructure as code); manual changes in production are forbidden except in an incident.
- Dev, staging and production are separate environments with separate secrets.

### P10. Backup and recovery

Policy: critical data can be restored within the recovery targets in the
application inventory.

Standards:
- Main database: continuous backup with point-in-time recovery (RPO 15 minutes), daily full backup.
- Backups are encrypted, stored in a separate cloud account, immutable for 30 days.
- A restore test is done every month and the result is recorded.
- Rule 3-2-1: 3 copies, 2 types of storage, 1 copy outside the main account.

### P11. Incident response

Policy: TechMarket is prepared to detect, contain and recover from security
incidents and to learn from them. The process follows NIST SP 800-61 Rev. 3.

Event vs incident:
- A security event is anything observable (a failed login, a WAF block).
- A security incident is an event or a series of events that violates the security policy, affects confidentiality, integrity or availability, or needs a coordinated response. Not every alert is an incident.

Severity levels:

| Level | Example | Response start | Who is notified |
|-------|---------|----------------|-----------------|
| SEV1 Critical | Customer data leak, payment fraud, ransomware, full outage | 15 min, 24/7 | CISO, CEO, legal |
| SEV2 High | Compromised staff account, admin panel accessed by an attacker, partial outage | 1 hour | CISO, Head of Engineering |
| SEV3 Medium | Malware on a laptop, vulnerability actively scanned but not exploited | 1 working day | AppSec team |
| SEV4 Low | Single phishing email reported, blocked attack | Next working day | Logged only |

Response phases (NIST):
1. Preparation: this policy, the team, contacts, playbooks, logging, backups, exercises.
2. Detection and analysis: alerts from monitoring and WAF, customer reports; confirm it is an incident, assign severity, open an incident ticket.
3. Containment: isolate the affected system, block attacker IPs and accounts, rotate leaked secrets.
4. Eradication and recovery: remove the cause, patch, restore from clean backups, monitor closely.
5. Post-incident activity: blameless review within 5 working days, lessons learned, update of policies and playbooks.

Preparation standards:
- Incident response team: incident commander (CISO or deputy), technical lead, communications lead, legal advisor.
- Contact list and escalation paths are kept outside the main systems (they must work when systems are down).
- Playbooks exist at least for: leaked secret, compromised account, data leak, ransomware, DDoS, malicious dependency in CI.
- Evidence (logs, disk images) is stored write-once with a record of who accessed it.
- Communication templates: internal notice, customer notice, notice to the regulator about a personal data leak.
- Tabletop exercise at least twice a year (see workshop plan 2).

Metrics:

| Metric | Meaning | Target |
|--------|---------|--------|
| MTTD | Mean time to detect | < 1 hour for SEV1/SEV2 |
| MTTA | Mean time to acknowledge an alert | < 15 minutes for SEV1 |
| MTTC | Mean time to contain | < 4 hours for SEV1 |
| MTTR | Mean time to recover | within the system RTO |
| Recurrence rate | Similar incidents repeating | decreasing every quarter |
| Playbook coverage | Important incident types with a playbook | 100% of the list above |
| Exercise completion | Planned exercises done | 2 per year |

### P12. Security awareness and training

Policy: every employee knows the security basics; technical staff get
role-specific training.

Standards:
- All employees: security onboarding in the first week, phishing awareness once a year.
- Developers: secure coding workshop once a year (workshop plan 1).
- Incident response team and engineers: tabletop exercise twice a year (workshop plan 2).
- Training completion is tracked; it is one of the security metrics.

## 2.4 Maturity: where TechMarket is and where this plan takes it

OWASP SAMM levels: 1 foundational (ad-hoc), 2 mature (repeatable and
documented), 3 advanced (automated and measured).

| SAMM business function | Before | With this plan | What moves it |
|------------------------|--------|----------------|---------------|
| Governance (strategy, policy, education) | 1 | 2 | Policies P1-P12, roles, yearly training plan |
| Design (threat assessment, requirements, architecture) | 1-2 | 2 | Threat model per High system, security requirements per feature |
| Implementation (secure build, deployment, defect management) | 2 | 2-3 | CI security gates already automated, vulnerability deadlines |
| Verification (architecture review, testing) | 1 | 2 | Security tests, yearly pentest, validation of fixes |
| Operations (incident, environment, operational management) | 1 | 2 | Incident response policy, monitoring, backups with restore tests |

Security milestones (lecture: ad-hoc -> repeatable -> defined -> measured -> optimized):

| Stage | TechMarket |
|-------|------------|
| 1 Ad-hoc | Before the course project: security depended on individual developers |
| 2 Repeatable | Now: CI security gates, threat model, hardened containers |
| 3 Defined | Target of this plan: written policies, inventory, incident response, training for all teams |
| 4 Measured | Next year: MTTD/MTTR, vulnerability deadlines met, training completion tracked |
| 5 Optimized | Later: metrics drive yearly improvements of the program |
