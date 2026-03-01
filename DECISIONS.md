# DECISIONS

1) **Backend framework: FastAPI (Python)**

- Fast iteration speed, clean routing and dependency injection.

2) **UI: server-rendered templates (Jinja2) + HTML forms**

- Avoids SPA complexity and build tooling while still delivering the required 3 screens.

3) **Database: SQLite for local development and Docker**

- Meets requirements and supports atomic conditional updates used for race-safety.

4) **Race-safety implementation: DB-level atomic conditional UPDATE**

- “Take in work” transitions `assigned → in_progress` using a single UPDATE with WHERE clause.
- If 0 rows are affected, return HTTP 409 Conflict.

5) **Auth: simplified session auth with seeded users**

- No password management; user chooses a seeded account (dispatcher/master).

6) **Layering: thin HTTP handlers, domain services, repositories**

- Keeps business rules (status transitions, permissions) testable.

7) **Optional audit log: request events table**

- Records who changed status and when, helpful for debugging and as a nice-to-have.
