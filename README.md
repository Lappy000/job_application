# Web service: “Repair service requests” (Test assignment)

## Architecture (high-level)

This project is a small monolithic web application with:

- **Backend**: Python + FastAPI (ASGI)
- **Server-side UI**: Jinja2 templates + HTML forms (3 required screens)
- **Auth (simplified)**: user selection / login by username (seeded users)
- **DB**: SQLite
- **Migrations**: Alembic
- **Tests**: pytest (at least 2 tests)
- **Optional extra**: audit log (“events”) for request status transitions

Why this architecture:

- Fast to implement and easy to run locally
- SQLite is enough for the assignment, and still allows **atomic UPDATE with a WHERE-condition** to implement the required race-safety
- Server-rendered pages avoid frontend build complexity while still providing the required UI

## Domain model

### Roles

- `dispatcher`
- `master`

### Request statuses

- `new`
- `assigned`
- `in_progress`
- `done`
- `canceled`

### Entities

**User**

- `id`
- `username` (unique)
- `role` (`dispatcher` | `master`)

**Request**

- `id`
- `clientName` (required)
- `phone` (required)
- `address` (required)
- `problemText` (required)
- `status` (enum)
- `assignedToId` (nullable FK → `users.id`)
- `createdAt`, `updatedAt`

**RequestEvent** (optional extra, but planned)

- `id`
- `requestId`
- `eventType` (e.g. `created`, `assigned`, `taken`, `done`, `canceled`)
- `fromStatus`, `toStatus` (nullable)
- `actorUserId` (nullable)
- `createdAt`
- `metaJson` (nullable)

## UI screens (required)

1) **Create request**

- Route: `GET /requests/new`
- Form submit: `POST /requests`
- Creates request with status `new`

2) **Dispatcher panel**

- Route: `GET /dispatcher`
- Features:
  - list requests
  - filter by status
  - assign a master (moves `new` → `assigned`, sets `assignedToId`)
  - cancel request (moves to `canceled`)

3) **Master panel**

- Route: `GET /master`
- Features:
  - list requests assigned to the current master
  - action “Take in work” (`assigned` → `in_progress`)
  - action “Finish” (`in_progress` → `done`)

## API / actions (internal POST endpoints)

Auth is session-based; UI uses standard HTML forms.

- `POST /auth/login` (choose user)
- `POST /auth/logout`

- `POST /requests` (create)
- `POST /dispatcher/requests/{id}/assign`
- `POST /dispatcher/requests/{id}/cancel`

- `POST /master/requests/{id}/take`
- `POST /master/requests/{id}/done`

## Race-safety requirement (“Take in work”)

The “Take in work” operation must be safe under parallel requests.

Implementation strategy (DB-level atomicity):

- Use a single SQL statement:

  ```sql
  UPDATE requests
  SET status = 'in_progress', updated_at = CURRENT_TIMESTAMP
  WHERE id = :id
    AND status = 'assigned'
    AND assigned_to_id = :current_master_id;
  ```

- Check affected rows:
  - `1` → success
  - `0` → refuse with HTTP **409 Conflict** and a clear message “Already taken / status changed”.

This guarantees that, even if two requests arrive at the same time, only one can transition the record from `assigned` to `in_progress`.

## Deliverables required by the assignment

- Source code
- DB migrations
- DB seeds:
  - 1 dispatcher
  - 2 masters
  - several requests
- [`README.md`](README.md:1): run instructions + test users + race-check instructions
- [`DECISIONS.md`](DECISIONS.md:1): 5–7 key decisions
- [`PROMPTS.md`](PROMPTS.md:1): log of all AI prompts with date/time
- At least **2 automated tests**

## Run (planned)

Preferred run mode: Docker Compose.

### Option A: Docker Compose

Prerequisite: Docker Desktop (or another Docker engine) is installed and running.

```bash
docker compose up --build
```

App: `http://localhost:8000`

### Option B: No Docker (Windows)

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

App: `http://localhost:8000`

Notes:

- DB migrations and seeds run automatically on application startup.

## Test users (seeded)

- `dispatcher` (role: dispatcher)
- `master_1` (role: master)
- `master_2` (role: master)

Login page: `http://localhost:8000/auth/login`

## How to verify the race condition safety

Goal: when two parallel “take in work” requests arrive, only one succeeds.

### Manual check (two terminals using curl)

1) Login as `master_1` and store cookies:

```bash
curl -i -c cookies.txt -X POST -d "username=master_1" http://localhost:8000/auth/login-username
```

2) Find a request id that is assigned to `master_1` and has status `assigned`.

Easiest way: login as `dispatcher` in browser, open dispatcher panel `http://localhost:8000/dispatcher` and look at the table.

3) In **two separate terminals**, run (replace `<ID>`):

```bash
curl -i -b cookies.txt -H "Accept: application/json" -X POST http://localhost:8000/master/requests/<ID>/take
```

Expected:

- one response is **200 OK**
- the other response is **409 Conflict** with a message like “Request already taken or status changed”

### Scripted check

If you have a POSIX shell available:

```bash
sh race_test.sh
```
