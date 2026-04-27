# Credential Detector

Two-stage (regex → LLM) credential scanner for code commits.
Backend: FastAPI + PostgreSQL. Frontend: React + Vite.

## Quick start (local dev)

```bash
# 1. Start postgres
docker compose up postgres -d

# 2. Run migrations
cd backend && uv run alembic upgrade head

# 3. Create users
uv run scripts/create_user.py admin secret123 security_team
uv run scripts/create_user.py dev   dev123

# 4. Start backend (port 8000)
uv run uvicorn app.main:app --reload

# 5. Start frontend (port 5173)
cd ../frontend && npm run dev
```

## Docker (full stack)

```bash
docker compose up --build
# frontend → http://localhost:3000
# backend  → http://localhost:8000/docs
```

## Key env vars (.env at project root)

| Variable               | Description                                          |
| ---------------------- | ---------------------------------------------------- |
| `LLM_PROVIDER`         | `openrouter`                                         |
| `OPENROUTER_API_KEY`   | API key                                              |
| `OPENROUTER_MODEL`     | e.g. `minimax/minimax-m2.7`                          |
| `DATABASE_URL`         | asyncpg connection string                            |
| `SECRET_KEY`           | JWT signing secret                                   |
| `GERRIT_URL`           | Gerrit base URL (leave empty to disable voting)      |
| `GERRIT_USER`          | Gerrit service account username                      |
| `GERRIT_HTTP_PASSWORD` | HTTP password from Gerrit user settings (not web)    |
| `GERRIT_LABEL`         | Label name on the change (default: Credential-Check) |
| `GERRIT_SSL_VERIFY`    | `true` / `false`                                     |

## Scan API

```bash
curl -X POST http://localhost:8000/api/v1/scan \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "commit_hash": "abc123",
    "repository": "org/repo",
    "gerrit": { "change_number": 12345, "patchset_number": 3 },
    "diffs": [{"file": "src/config.py", "content": "@@ -0,0 +1 @@\n+API_KEY = \"AKIAIOSFODNN7EXAMPLE\""}]
  }'
```

The `gerrit` field is optional. When present, the scanner records the change/patchset and
automatically POSTs a `+1` on `GERRIT_LABEL` once all findings are resolved or marked
false positive. Vote status (`pending` / `voted` / `failed`) is stored on the scan record.

## False-positive workflow

- **high** → `pending_review` → security team approves/rejects at `/review` → if approved and all resolved, Gerrit `+1`
- **medium/low** → immediately `false_positive`, stored for audit → if all resolved, Gerrit `+1`

## Project layout

```
backend/
  app/
    config.py          # settings (loads root .env)
    main.py            # FastAPI app + routers
    api/               # route handlers
    auth/              # JWT + password hashing
    core/
      regex_engine.py  # 15 credential patterns + diff parser
      llm_scanner.py   # OpenAI-compatible LLM confirmation
      gerrit.py        # async Gerrit REST vote (+1 when all findings resolved)
    db/
      models.py        # SQLAlchemy ORM (Scan has gerrit_change_number/patchset_number/vote_status)
      crud.py          # DB operations
  alembic/             # migrations (001 initial, 002 gerrit fields, 003 created_at index, 004 repository index)
  tests/               # pytest suite (test_gerrit.py, test_eval.py, test_history.py)
  scripts/create_user.py
frontend/
  src/
    pages/             # Dashboard, ScanResult, ReviewQueue, Login, ScanHistory (security_team only)
    components/        # FindingCard, SeverityBadge, Navbar
    api/client.ts      # axios + all API calls
    context/AuthContext.tsx
```

## Admin history page

`GET /api/v1/history` — paginated scan list with finding counts (security_team only).
Filters: `repository` (exact match), `from_date`, `to_date`, `status`. Pagination: `page`, `page_size` (max 100).

`GET /api/v1/history/repositories` — distinct non-null repository names, sorted (security_team only).
Used to populate the repository combobox on the history page.
