# Lab 13 - Enterprise security plan for TechMarket

Topic: create an enterprise plan. Target: get close to mature security
planning (Lecture 13, Enterprise AppSec and Incident management).

Organization: TechMarket, an online store of smartphones and accessories
(our SSSD group project, github.com/heilagg/TechMarket-Secure), described as
a company running the store in production.

## Documents

| Lab step | Document |
|----------|----------|
| 1. Map of all applications and supporting services | [01-application-inventory.md](01-application-inventory.md) |
| 2. Main policies and standards | [02-policies-and-standards.md](02-policies-and-standards.md) |
| 3. At least 2 security workshop plans | [03-workshops.md](03-workshops.md) |

## Summary

- Inventory: 18 systems (core, third-party, supporting, corporate) with
  owner, purpose, business criticality, data classification, hosting,
  Internet exposure, dependencies, authentication, RTO/RPO, known risks
  and security criticality.
- Policies: 12 policies (P1-P12) with mandatory standards, procedures and
  guidelines, roles and responsibilities, incident response process by
  NIST SP 800-61 Rev. 3 with severity levels and metrics.
- Workshops: secure coding on the TechMarket code (4 h), incident response
  tabletop exercise (3 h), phishing awareness for all staff (1 h).
- Maturity: current and target OWASP SAMM levels per business function.

## How the plan uses previous labs

| Lab | Used in the plan |
|-----|------------------|
| Lab 10 - secrets management (Vault) | Secrets store in the inventory, policy P4 |
| Lab 11 - segmentation, hardened containers | Policy P9 (cloud and infrastructure), reverse proxy in the inventory |
| Lab 12 - WAF and monitoring | Reverse proxy + WAF and Monitoring in the inventory, policies P6 and P7 (virtual patching), alerts in workshop 2 |
| TechMarket project | Real code, CI security gates and threat model referenced in P5, P8 and workshop 1 |

## Mapping to Lecture 13

| Lecture topic | Where in the plan |
|---------------|-------------------|
| OWASP SAMM and maturity levels | 02, section 2.4 |
| Roles (executive, CISO, AppSec, developers, QA, DevOps, SOC, product owner) | 02, section 2.2; workshop audiences in 03 |
| Policy, standard, procedure, guideline | 02, section 2.1 and every policy |
| Required policy topics (authentication, MFA, data, encryption, API, logging, vulnerabilities, third parties, cloud, incidents) | 02, policies P2-P11 |
| Application inventory | 01 |
| Security milestones (ad-hoc to optimized) | 02, section 2.4 |
| Secure SDLC | 02, policy P5; workshop 1 |
| Security event vs incident | 02, policy P11 |
| Incident preparedness (team, contacts, severity, playbooks, evidence, backups, templates, exercises) | 02, policies P10 and P11; workshop 2 |
| NIST incident response | 02, policy P11; workshop 2 checklist |
| Metrics MTTD, MTTA, MTTC, MTTR, recurrence, playbook coverage, exercise completion | 02, policy P11; workshop 2 outputs |
