# 3. Security training workshops - TechMarket

Training is required by policy P12. The plan has two main workshops and one
short awareness session for all staff.

| # | Workshop | Audience | Format | Duration | Frequency |
|---|----------|----------|--------|----------|-----------|
| 1 | Secure coding for TechMarket | Developers, QA, Tech Lead | Hands-on, on the real code | 4 hours | Once a year + for every new developer |
| 2 | Incident response tabletop exercise | Incident response team, Engineering, Product, Support, management | Discussion-based simulation | 3 hours | Twice a year |
| 3 | Phishing and social engineering | All employees | Short interactive session | 1 hour | Once a year + onboarding |

---

## Workshop 1. Secure coding for TechMarket

### Goal
Developers can recognize and fix the most common vulnerabilities in Django
and DRF code, and know which security gates exist in our pipeline and why.

### Audience and prerequisites
- Backend developers, QA, Tech Lead (up to 12 people)
- Laptop with Docker and the TechMarket repository; basic Django knowledge

### Learning outcomes
After the workshop a participant can:
1. Explain the OWASP Top 10 and OWASP API Top 10 items most relevant to TechMarket.
2. Find and fix IDOR/BOLA, XSS, SQL injection and secrets in code.
3. Read a Bandit / Semgrep / pip-audit finding and decide: fix, or false positive.
4. Apply the secure coding standard (policy P5) in a pull request.

### Agenda

| Time | Block | Content | Format |
|------|-------|---------|--------|
| 0:00 - 0:15 | Opening | Why it matters: a real data leak story, what our customer data is worth, policies P2, P3, P5 | Talk |
| 0:15 - 0:30 | Pre-quiz | 10 questions to measure the starting level | Quiz |
| 0:30 - 1:15 | Broken access control | IDOR in the orders API: user A reads order of user B. Fix: filter querysets by `request.user`, object-level permissions in DRF | Demo + lab |
| 1:15 - 1:30 | Break | | |
| 1:30 - 2:15 | Injection and XSS | SQL injection through `raw()` / `extra()` vs ORM; XSS through `mark_safe` and `|safe` in templates; why CSP and auto-escaping matter | Demo + lab |
| 2:15 - 2:45 | Authentication and secrets | Argon2id, JWT lifetimes, rate limiting of login; a secret committed to Git: why deleting it is not enough, rotation | Demo + lab |
| 2:45 - 3:00 | Break | | |
| 3:00 - 3:30 | Our pipeline | Walk through `.github/workflows/security.yml`: gitleaks, Bandit, Semgrep, pip-audit, Dependabot; triage of real findings; how to write a Semgrep rule (`semgrep-rules/`) | Demo |
| 3:30 - 3:50 | Capture the flag | Teams get a branch with 5 planted bugs; first team to fix all of them with passing tests wins | Team exercise |
| 3:50 - 4:00 | Post-quiz and feedback | Same 10 questions, feedback form | Quiz |

### Lab tasks (on a training branch of TechMarket)
1. `GET /api/orders/<id>/` returns any order: fix it and add a test that user A gets 404 for user B's order.
2. The product search uses a raw SQL query: rewrite it with the ORM and prove `' OR 1=1 --` no longer works.
3. A product review is rendered with `|safe`: show the XSS, remove it, add a test.
4. A developer committed an API key: find it with gitleaks, remove it, and describe the rotation steps.
5. Login has no rate limit: add throttling in DRF and test it.

### Materials
- Training branch with planted vulnerabilities (never deployed)
- Cheat sheet: secure coding standard P5 on one page
- OWASP Top 10, OWASP API Security Top 10, Django security documentation

### How we measure success
- Average score post-quiz vs pre-quiz: at least +30%
- Every participant fixes at least 4 of 5 lab tasks
- Next 3 months: fewer security findings per pull request in CI compared with the 3 months before
- Feedback score at least 4 of 5

---

## Workshop 2. Incident response tabletop exercise

### Goal
The team practices the incident response process (policy P11, NIST SP
800-61) on a realistic scenario, finds gaps in playbooks, contacts and
tools before a real incident does.

### Audience and roles
- Incident commander: CISO
- Technical lead: Head of Engineering
- Engineers: DevSecOps Lead, SRE, backend developer
- Communications: Product Owner
- Customer side: Head of Customer Support
- Observer from management: CEO (for SEV1 decisions)
- Facilitator: AppSec Lead (runs the scenario, does not play)
- Scribe: writes down every decision and its time

### Rules
- Discussion only: nobody touches production.
- No blame: we test the process, not people.
- Answer as you would really act today, with the tools we really have.

### Scenario: "A leaked key and a strange order list"

The scenario is given in steps ("injects"). After each inject the team
discusses for about 15-20 minutes.

| Inject | Time in scenario | What happens | Questions for the team |
|--------|------------------|--------------|------------------------|
| 1 | Monday 09:10 | Grafana alert: many `403` on `/api/orders/` from several IPs, then a spike of successful `200` responses. WAF did not block anything | Is this an event or an incident? Who is on call? Which severity? Where do we look first? |
| 2 | 09:40 | A security researcher emails security@: "your JWT signing key is in a public GitHub fork of your repository" | How do we check? Who can rotate the key? What happens to all logged-in customers after rotation? |
| 3 | 10:30 | Logs show forged tokens were used to read orders of about 2,000 customers (names, phones, addresses) | Severity now? Containment steps? Do we take the API offline? Who decides? |
| 4 | 12:00 | A journalist asks for a comment; customers write to support about strange calls "from TechMarket" | Who speaks to the press? What does support answer? Do we notify customers and the regulator, and when? |
| 5 | Next day | Key rotated, fork removed, API back online | How do we confirm the attacker is out? What goes into the post-incident review? |

### Expected actions (facilitator checklist)
- Classify as SEV1 after inject 3 (personal data leak).
- Open an incident ticket, start a timeline, keep evidence (logs) write-once.
- Containment: rotate the JWT signing key and Django `SECRET_KEY` from Vault, invalidate all sessions and refresh tokens, block attacker IPs on the WAF.
- Find the root cause: how the key got into Git (gitleaks should have stopped it), check CI and access logs.
- Communication: use the prepared templates, one spokesperson, support gets a script.
- Legal: notify about the personal data leak according to Kazakhstan law.
- Recovery: deploy fixed version, closer monitoring for 2 weeks.

### Agenda

| Time | Block |
|------|-------|
| 0:00 - 0:15 | Introduction: goals, rules, roles, reminder of SEV levels and NIST phases |
| 0:15 - 2:00 | Scenario: injects 1-5 with discussion |
| 2:00 - 2:15 | Break |
| 2:15 - 2:45 | Hot wash: what worked, what was missing |
| 2:45 - 3:00 | Action items with owners and deadlines |

### Outputs
- Timeline of decisions written by the scribe
- Measured times in the exercise: time to declare an incident (MTTD/MTTA analogue), time to the containment decision (MTTC analogue)
- List of gaps: missing playbooks, unclear owners, wrong contacts, missing alerts or logs
- Action items, for example: "playbook for leaked signing key", "alert on spike of 200 after many 403", "check forks for secrets"

### How we measure success
- All 5 NIST phases were covered in the discussion
- The team reached a SEV1 decision and a containment decision within the planned time
- 100% of action items have an owner and a deadline; they are checked at the next exercise
- Playbook coverage (policy P11 metric) grows after each exercise

---

## Workshop 3. Phishing and social engineering (all staff)

### Goal
Every employee recognizes phishing and social engineering and knows how to
report it.

### Agenda (1 hour)

| Time | Content |
|------|---------|
| 0:00 - 0:15 | How attackers target an online store: fake "payment provider" emails, fake courier SMS, calls to support asking to change a customer email |
| 0:15 - 0:35 | Game: 10 real-looking emails, decide phishing or legitimate, discuss the signs |
| 0:35 - 0:50 | Rules: MFA everywhere, never share codes, check requests through a second channel, how to report (security@ / "Report phishing" button) |
| 0:50 - 1:00 | Quiz |

### How we measure success
- Quiz score at least 80%
- Quarterly phishing simulation: click rate goes down, report rate goes up
