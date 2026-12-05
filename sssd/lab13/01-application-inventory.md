# 1. Application inventory - TechMarket

TechMarket is an online store of smartphones and accessories (Django + DRF).
This inventory describes TechMarket as a company running the store in
production. Systems that already exist in the project or in previous labs
are marked "implemented"; the rest are the assumed production setup.

## 1.1 Classification scales

Business criticality (impact of downtime on the business):

| Level | Meaning |
|-------|---------|
| High | Sales stop or the company cannot operate |
| Medium | A business process is degraded, a workaround exists |
| Low | Minor inconvenience |

Data classification:

| Class | Examples | Who may access |
|-------|----------|----------------|
| Public | catalog, prices, product images | anyone |
| Internal | source code, architecture, logs without personal data | employees |
| Confidential | orders, revenue, admin data, secrets | employees with a business need |
| Personal | customer name, email, phone, address, order history | only roles that process orders, by law (RK Law on Personal Data) |

Security criticality is derived from business criticality, data class and
Internet exposure:

- High: personal or confidential data, or Internet-exposed, or holds credentials/secrets
- Moderate: internal data, not directly exposed
- Low: public data only

Recovery requirements: RTO (Recovery Time Objective) is how fast the system
must be back; RPO (Recovery Point Objective) is how much data we may lose.

## 1.2 Systems overview

| # | System | Business criticality | Hosting | Internet exposure | Data classification | Security criticality |
|---|--------|---------------------|---------|-------------------|---------------------|----------------------|
| 1 | Storefront | High | Cloud VM, Docker | Yes (via WAF) | Personal, Public | High |
| 2 | REST API | High | Cloud VM, Docker | Yes (via WAF) | Personal | High |
| 3 | Admin panel | High | Cloud VM, Docker | No (VPN only) | Personal, Confidential | High |
| 4 | Main database | High | Cloud VM, Docker, isolated network | No | Personal, Confidential | High |
| 5 | Identity provider (Keycloak) | High | Cloud VM, Docker | Login page only | Credentials | High |
| 6 | Payment gateway | High | Third party (SaaS) | Yes | Payment tokens | High |
| 7 | Delivery partner API | Medium | Third party (SaaS) | Outbound only | Personal | High |
| 8 | Transactional email | Medium | Third party (SaaS) | Outbound only | Personal (email) | Moderate |
| 9 | Media storage + CDN | Low | Cloud object storage + CDN | Yes | Public | Low |
| 10 | Reverse proxy + WAF | High | Cloud VM, Docker | Yes (only entry point) | Transit of all data | High |
| 11 | GitHub + GitHub Actions | High | SaaS | Yes | Internal, CI secrets | High |
| 12 | Container registry | Medium | Cloud registry | No (private) | Internal | Moderate |
| 13 | Secrets store (Vault) | High | Cloud VM, isolated network | No | All secrets | High |
| 14 | Monitoring and logs | Medium | Cloud VM, Docker | No (VPN only) | Internal, Personal (IP addresses) | Moderate |
| 15 | Database backups | High | Separate cloud storage account | No | Personal, Confidential | High |
| 16 | VPN / bastion | High | Cloud VM | Yes (VPN port only) | Access to everything internal | High |
| 17 | Corporate workspace (email, docs) | Medium | SaaS (Google Workspace) | Yes | Internal, Confidential | Moderate |
| 18 | Customer support helpdesk | Medium | SaaS | Yes | Personal | High |

## 1.3 System cards

### 1. Storefront
- Owner: Head of Engineering
- Purpose: customers browse the catalog, register, log in, use the cart, place orders, use the lucky-wheel coupon
- Status: implemented (Django templates)
- Dependencies: Main database, Keycloak, Payment gateway, Media storage/CDN, Transactional email
- Authentication: Django session cookie (Secure, HttpOnly); planned SSO via Keycloak (OIDC)
- Recovery: RTO 1 h, RPO 15 min
- Known risks: XSS, CSRF, account takeover by credential stuffing, coupon/price abuse (business logic), bots

### 2. REST API (`/api/`)
- Owner: Head of Engineering
- Purpose: token login, create, read, change and delete own orders
- Status: implemented (DRF)
- Dependencies: Main database
- Authentication: JWT (SimpleJWT), access token 15 min, refresh 1 day; role-based authorization on the server
- Recovery: RTO 1 h, RPO 15 min
- Known risks: BOLA/IDOR (access to another customer's order), token theft, missing rate limits, mass assignment

### 3. Admin panel (`/admin/`)
- Owner: Head of Engineering
- Purpose: staff manage products, prices, stock and orders
- Status: implemented (Django admin)
- Dependencies: Main database, VPN
- Authentication: staff accounts with MFA, reachable only through VPN
- Recovery: RTO 4 h, RPO 15 min
- Known risks: full control of the store if compromised, phishing of staff, excessive staff permissions

### 4. Main database
- Owner: Head of Engineering (data owner for customer data: Product Owner)
- Purpose: users, products, orders, customer profiles and coupons
- Status: implemented as SQLite for development; PostgreSQL in production (as in Lab 11)
- Dependencies: Backups
- Authentication: separate least-privilege DB role for the app (as in Lab 11), admin role only for DBAs; encryption at rest
- Recovery: RTO 1 h, RPO 15 min (point-in-time recovery)
- Known risks: SQL injection through the app, data leak, ransomware, lost data without tested backups

### 5. Identity provider (Keycloak) + its database
- Owner: AppSec Lead
- Purpose: central login (OIDC) for customers and SSO for staff tools
- Status: implemented locally (`infra/docker-compose.yml`), production planned
- Dependencies: Keycloak PostgreSQL, Transactional email (password reset)
- Authentication: admin console only through VPN, admin accounts with MFA
- Recovery: RTO 1 h, RPO 1 h
- Known risks: compromise gives access to all accounts, misconfigured redirect URIs, weak admin password, outdated version

### 6. Payment gateway
- Owner: Product Owner (contract), AppSec Lead (integration)
- Purpose: card payments (for example Kaspi Pay or Halyk ePay)
- Status: assumed
- Dependencies: Storefront, REST API
- Authentication: API keys in Vault, webhook signatures verified
- Recovery: depends on the provider SLA; fallback: cash on delivery
- Known risks: forged payment webhooks, leaked API key, card data entering our systems (we keep only provider tokens, so card data stays outside our PCI DSS scope)

### 7. Delivery partner API
- Owner: Product Owner
- Purpose: create deliveries, track status
- Status: assumed
- Dependencies: Main database
- Authentication: API key in Vault, outbound HTTPS only
- Recovery: RTO 1 day (manual process as workaround)
- Known risks: we send customer names, phones and addresses to a third party: needs a data processing agreement and minimal data sharing

### 8. Transactional email
- Owner: Head of Engineering
- Purpose: order confirmations, password reset
- Status: assumed (SMTP provider)
- Dependencies: Storefront, Keycloak
- Authentication: SMTP credentials in Vault; SPF, DKIM, DMARC for the domain
- Recovery: RTO 4 h
- Known risks: phishing that spoofs our domain, leaked SMTP credentials used for spam

### 9. Media storage + CDN
- Owner: Head of Engineering
- Purpose: product images
- Status: assumed (local `media/` in development)
- Dependencies: none
- Authentication: write access only for the app; public read
- Recovery: RTO 1 day
- Known risks: malicious file upload (only images, re-encoded), public write by misconfiguration

### 10. Reverse proxy + WAF
- Owner: DevOps / SRE
- Purpose: single entry point, TLS, rate limiting, blocking SQLi/XSS
- Status: implemented in Lab 11 (nginx) and Lab 12 (ModSecurity + OWASP CRS)
- Dependencies: Storefront, REST API
- Authentication: n/a; config only through Git and CI
- Recovery: RTO 30 min
- Known risks: WAF bypass, false positives blocking customers, expired TLS certificate

### 11. GitHub + GitHub Actions
- Owner: DevSecOps Lead
- Purpose: source code, code review, CI/CD with security gates
- Status: implemented (gitleaks, Bandit, Semgrep, pip-audit, Dependabot, protected main branch, CODEOWNERS)
- Dependencies: Container registry, Vault
- Authentication: GitHub accounts with mandatory 2FA, least-privilege tokens, OIDC to the cloud instead of long-lived keys
- Recovery: RTO 1 day
- Known risks: supply chain attack through the pipeline, leaked CI secrets, malicious dependency, compromised third-party action

### 12. Container registry
- Owner: DevOps / SRE
- Purpose: store built Docker images
- Status: assumed
- Dependencies: GitHub Actions
- Authentication: push only from CI, pull only from production servers
- Recovery: RTO 1 day (images can be rebuilt)
- Known risks: image tampering (mitigation: image signing), vulnerable base images (mitigation: Trivy scan)

### 13. Secrets store (Vault)
- Owner: DevSecOps Lead
- Purpose: DB passwords, API keys, Django `SECRET_KEY`, JWT signing keys
- Status: implemented as a demo in Lab 10
- Dependencies: Backups
- Authentication: short-lived tokens per service, audit log enabled
- Recovery: RTO 1 h
- Known risks: single place with all secrets: compromise is critical; lost unseal keys mean lost secrets

### 14. Monitoring and logs
- Owner: DevOps / SRE (security alerts: SOC / Incident response)
- Purpose: metrics, logs, dashboards, alerts
- Status: implemented in Lab 12 (Prometheus, Loki, Alloy, Grafana)
- Dependencies: all systems
- Authentication: Grafana with SSO and MFA, only through VPN
- Recovery: RTO 4 h, logs retained 90 days
- Known risks: personal data or secrets in logs, attacker deleting logs (mitigation: central storage), alert fatigue

### 15. Database backups
- Owner: DevOps / SRE
- Purpose: restore data after failure, ransomware or human error
- Status: assumed
- Dependencies: Main database, Keycloak database
- Authentication: separate cloud account, write-only for the backup job, immutable (object lock)
- Recovery: restore tested monthly
- Known risks: backups deleted together with production, never-tested restore, unencrypted copies of personal data

### 16. VPN / bastion
- Owner: DevOps / SRE
- Purpose: staff access to admin panel, Grafana, servers
- Status: assumed
- Dependencies: Keycloak (SSO)
- Authentication: SSO + MFA, personal accounts, session logging
- Recovery: RTO 2 h (break-glass account for emergencies)
- Known risks: stolen VPN credentials give access to the internal network (mitigation: Zero Trust, each system still requires its own login)

### 17. Corporate workspace
- Owner: IT administrator
- Purpose: corporate email, documents, calendars
- Status: assumed
- Dependencies: none
- Authentication: SSO + MFA
- Recovery: provider SLA
- Known risks: phishing, oversharing of documents, account takeover

### 18. Customer support helpdesk
- Owner: Head of Customer Support
- Purpose: customer requests, returns, complaints
- Status: assumed
- Dependencies: Main database (read-only order lookup)
- Authentication: SSO + MFA, support role sees only orders it needs
- Recovery: RTO 1 day
- Known risks: social engineering ("I forgot my password, change my email"), support agents seeing more personal data than needed

## 1.4 Data flows

```
Customer -> WAF -> Storefront / REST API -> Main database
                                         -> Payment gateway (payment token)
                                         -> Delivery partner (name, phone, address)
                                         -> Transactional email (email)
Staff -> VPN -> Admin panel, Grafana, servers
GitHub -> GitHub Actions -> Container registry -> production servers
All systems -> Monitoring and logs
Main database -> Backups
```

## 1.5 Priorities

The highest-priority systems for security controls are those that are
Internet-exposed and hold personal data or credentials: Storefront, REST
API, Keycloak, Payment integration, and the supply chain (GitHub Actions).
Systems with all secrets or all data (Vault, Backups, Main database) need
the strongest isolation even though they are not exposed.
