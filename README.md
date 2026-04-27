# Credential Detector

Scans code commits for leaked secrets and credentials using a two-stage pipeline: fast regex patterns followed by LLM confirmation to eliminate false positives.

**Targets: recall ≥ 98%, precision ≥ 90%**

---

## How it works

```
git commit diff
      │
      ▼
 Stage 1 — Regex         15 patterns (AWS keys, GitHub tokens, DB URLs, passwords, …)
      │                  Fast, synchronous, high recall
      ▼
 Stage 2 — LLM           OpenAI-compatible API (OpenRouter / Gemini / …)
      │                  Confirms each hit, rejects placeholders & env-var references
      ▼
  Findings               file · line · type · severity · confidence · LLM reason
      │
      ▼
 Web UI / API            Developers review, mark false positives
      │                  High-severity FPs require security-team approval
      ▼
 Gerrit vote             When all findings resolved → POST +1 on Credential-Check label
                         (optional — only fires when GERRIT_URL is configured)
```

---

## Quick start

### Option A — Docker (recommended)

```bash
# 1. Clone and copy env file
cp .env.example .env
# Edit .env: set OPENROUTER_API_KEY (or another provider), SECRET_KEY

# 2. Start everything
docker-compose up --build -d

# 3. Create users
docker-compose exec -T backend uv run scripts/create_user.py admin secret123 security_team
docker-compose exec -T backend uv run scripts/create_user.py dev   dev123

# Web UI  → http://localhost:3000
# API docs → http://localhost:8000/docs
```

### Option B — Local dev

```bash
# Terminal 1 — PostgreSQL
docker-compose up postgres -d

# Terminal 2 — Backend
cd backend
uv sync
uv run alembic upgrade head
uv run scripts/create_user.py admin secret123 security_team
uv run scripts/create_user.py dev   dev123
uv run uvicorn app.main:app --reload
# → http://localhost:8000

# Terminal 3 — Frontend
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

---

## Configuration (`.env`)

Copy `.env.example` to `.env` and fill in:

```dotenv
# LLM provider
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=minimax/minimax-m2.7   # any OpenAI-compatible model

# Database (auto-set by docker-compose; override for local dev)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/credential_detector

# JWT signing secret — change this in production
SECRET_KEY=change-me-in-production

# Gerrit integration (optional — leave GERRIT_URL empty to disable)
GERRIT_URL=https://gerrit.your-company.com
GERRIT_USER=ci-bot
GERRIT_HTTP_PASSWORD=<HTTP password from Gerrit user settings>
GERRIT_LABEL=Credential-Check          # label name on the change
GERRIT_SSL_VERIFY=true
```

Supported LLM providers (all OpenAI-compatible):

| `LLM_PROVIDER`        | `OPENROUTER_API_KEY` / base URL                |
| --------------------- | ---------------------------------------------- |
| `openrouter`          | `sk-or-v1-…` at `https://openrouter.ai/api/v1` |
| Any OpenAI-compatible | Set provider and key accordingly               |

---

## API usage

### 1 — Authenticate

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=dev&password=dev123"
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Save the token:

```bash
TOKEN="eyJhbGci..."
```

---

### 2 — Scan a commit

Send the unified diff of each changed file. The `content` field accepts either:

- A unified diff (lines starting with `+` are scanned)
- Raw file content (every line is scanned)

Include the optional `gerrit` object to enable automatic Gerrit voting once all findings are resolved:

```bash
curl -X POST http://localhost:8000/api/v1/scan \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "commit_hash": "f4a2b1c9e8d7",
    "repository": "acme/payment-service",
    "gerrit": { "change_number": 12345, "patchset_number": 3 },
    "diffs": [
      {
        "file": "src/config/database.py",
        "content": "@@ -10,6 +10,9 @@\n import os\n \n+DB_PASSWORD = \"Tr0ub4dor&3\"\n+DB_URL = \"postgresql://app_user:Tr0ub4dor&3@prod-db.internal:5432/payments\"\n+AWS_ACCESS_KEY_ID = \"AKIA5XJMV7RKL3ABCDEF\"\n TIMEOUT = 30"
      },
      {
        "file": "src/utils/notify.py",
        "content": "@@ -1,4 +1,5 @@\n import requests\n+SLACK_TOKEN = \"<your-slack-bot-token>\"\n WEBHOOK_URL = os.environ.get(\"WEBHOOK_URL\")\n"
      },
      {
        "file": "tests/test_auth.py",
        "content": "@@ -5,3 +5,4 @@\n import pytest\n+TEST_PASSWORD = \"testpassword123\"\n def test_login():\n     pass\n"
      }
    ]
  }'
```

**Response:**

```json
{
  "scan_id": "7dc48f24-e2c8-42ee-82dc-d71abafb99f7",
  "repository": "acme/payment-service",
  "commit_hash": "f4a2b1c9e8d7",
  "total_findings": 3,
  "findings": [
    {
      "id": "45c5ec96-...",
      "file": "src/config/database.py",
      "line_number": 13,
      "credential_type": "Password Assignment",
      "severity": "high",
      "snippet": "DB_PASSWORD = \"Tr0ub4dor&3\"",
      "confidence": 0.85,
      "status": "active",
      "llm_reason": "Hardcoded database password with high entropy in production config file."
    },
    {
      "id": "d7673778-...",
      "file": "src/config/database.py",
      "line_number": 14,
      "credential_type": "Database Connection URL",
      "severity": "high",
      "snippet": "DB_URL = \"postgresql://app_user:Tr0ub4dor&3@prod-db.internal:5432/payments\"",
      "confidence": 0.92,
      "status": "active",
      "llm_reason": "Production database connection string with embedded password."
    },
    {
      "id": "f2c06e65-...",
      "file": "src/config/database.py",
      "line_number": 15,
      "credential_type": "AWS Access Key ID",
      "severity": "high",
      "snippet": "AWS_ACCESS_KEY_ID = \"AKIA5XJMV7RKL3ABCDEF\"",
      "confidence": 0.95,
      "status": "active",
      "llm_reason": "Valid AWS Access Key ID format in production configuration."
    }
  ]
}
```

**What the LLM automatically filtered out (not in findings):**

- `WEBHOOK_URL = os.environ.get("WEBHOOK_URL")` — env var reference, not a literal secret
- `TEST_PASSWORD = "testpassword123"` in `tests/` — test value

---

### 3 — View scan results

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/scans/7dc48f24-e2c8-42ee-82dc-d71abafb99f7
```

---

### 4 — Mark a finding as false positive

```bash
curl -X PUT http://localhost:8000/api/v1/findings/45c5ec96-.../false-positive \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"reason": "This is a test environment config, not production"}'
```

**Response differs by severity:**

| Severity | Outcome                                      | `review_status` |
| -------- | -------------------------------------------- | --------------- |
| `high`   | Sent to security team for approval           | `pending`       |
| `medium` | Auto-approved, finding marked false positive | `auto_approved` |
| `low`    | Auto-approved, finding marked false positive | `auto_approved` |

```json
{
  "id": "req-uuid",
  "finding_id": "45c5ec96-...",
  "review_status": "pending",
  "message": "Submitted for security team review (high severity requires approval)"
}
```

---

### 5 — Security team: review queue

```bash
# List pending high-severity FP requests (security_team role required)
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  http://localhost:8000/api/v1/review

# Approve (marks finding as false_positive)
curl -X PUT http://localhost:8000/api/v1/review/<request_id>/approve \
  -H "Authorization: Bearer $ADMIN_TOKEN"

# Reject (finding stays active)
curl -X PUT http://localhost:8000/api/v1/review/<request_id>/reject \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

---

### 6 — List recent scans

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/scans?skip=0&limit=20"
```

---

## Web UI

| URL                               | Who                  | What                                   |
| --------------------------------- | -------------------- | -------------------------------------- |
| `http://localhost:3000/login`     | Everyone             | Login                                  |
| `http://localhost:3000/`          | Everyone             | Dashboard — list of recent scans       |
| `http://localhost:3000/scan/<id>` | Everyone             | Scan detail — findings with FP buttons |
| `http://localhost:3000/review`    | `security_team` only | Pending FP approval queue              |

The scan detail URL is constructed from the `scan_id` in the API response:

```
http://localhost:3000/scan/7dc48f24-e2c8-42ee-82dc-d71abafb99f7
```

---

## False positive workflow

```
Developer clicks "False positive?" on a finding
         │
         ├─ severity == high
         │       └─ finding → pending_review
         │          FP request → pending
         │          Security team sees it at /review
         │               ├─ Approve → finding → false_positive
         │               │            ↓ if all findings resolved
         │               │            Gerrit POST +1 on Credential-Check
         │               └─ Reject  → finding → active
         │
         └─ severity == medium or low
                 └─ finding → false_positive immediately
                    FP request → auto_approved (kept for audit)
                    ↓ if all findings resolved
                    Gerrit POST +1 on Credential-Check
```

The Gerrit vote fires only when:

1. `GERRIT_URL` is configured, and
2. the scan was submitted with a `gerrit.change_number`, and
3. zero active findings remain for that scan

Vote status is tracked on the scan (`pending` → `voted` or `failed`) and visible in `GET /scans/:id`.

---

## Detected credential types

| Pattern                                                   | Severity |
| --------------------------------------------------------- | -------- |
| AWS Access Key ID (`AKIA…`)                               | high     |
| AWS Secret Access Key                                     | high     |
| GitHub Token (`ghp_`, `gho_`, `ghs_`, …)                  | high     |
| Google API Key (`AIza…`)                                  | high     |
| Slack Token (`xoxb-`, `xoxp-`, …)                         | high     |
| Stripe Secret Key (`sk_live_…`)                           | high     |
| SendGrid API Key (`SG.…`)                                 | high     |
| OpenAI API Key (`sk-…`, `sk-proj-…`)                      | high     |
| OpenRouter API Key (`sk-or-v1-…`)                         | high     |
| PEM Private Key (`-----BEGIN … PRIVATE KEY-----`)         | high     |
| Database Connection URL (postgres, mysql, mongodb, redis) | high     |
| JWT Token (`eyJ…`)                                        | medium   |
| Password assignment (`password =`, `passwd:`, `"pwd": …`) | medium   |
| API Key assignment (`api_key =`, `apikey:`)               | medium   |
| Secret assignment (`client_secret =`, `SECRET_KEY =`)     | low      |

The LLM stage filters out: placeholder values (`your-key-here`, `CHANGE_ME`, `xxx`), environment variable references (`os.environ[…]`, `process.env.X`), template strings, and obvious test/dummy values.

---

## CI/CD integration

### Gerrit + Jenkins

The scanner integrates with an existing Jenkins Gerrit trigger pipeline. Jenkins sends the initial `-1` on `Credential-Check`; the scanner sends `+1` once all findings are resolved.

**Jenkins pipeline snippet:**

```groovy
pipeline {
  agent any
  stages {
    stage('Credential Scan') {
      steps {
        script {
          // Collect per-file diffs as JSON array
          def diffs = []
          sh("git diff-tree --no-commit-id -r --name-only ${GERRIT_PATCHSET_REVISION}").trim().split('\n').each { f ->
            def content = sh(script: "git show ${GERRIT_PATCHSET_REVISION}:${f} || true", returnStdout: true)
            diffs << [file: f, content: content]
          }

          def body = groovy.json.JsonOutput.toJson([
            commit_hash : GERRIT_PATCHSET_REVISION,
            repository  : GERRIT_PROJECT,
            gerrit      : [
              change_number  : GERRIT_CHANGE_NUMBER.toInteger(),
              patchset_number: GERRIT_PATCHSET_NUMBER.toInteger(),
            ],
            diffs: diffs,
          ])

          def resp = sh(
            script: """curl -s -X POST ${SCANNER_URL}/api/v1/scan \
              -H 'Authorization: Bearer ${SCANNER_TOKEN}' \
              -H 'Content-Type: application/json' \
              -d '${body}'""",
            returnStdout: true
          ).trim()

          def findings = readJSON(text: resp).total_findings
          if (findings > 0) {
            // Jenkins votes -1; scanner will vote +1 when all FPs resolved
            gerritReview labels: ['Credential-Check': -1],
              message: "[Credential Scanner] ${findings} potential credential(s) found. Review: ${SCANNER_URL}/scan/${readJSON(text: resp).scan_id}"
            error("Credential scan failed: ${findings} finding(s)")
          } else {
            gerritReview labels: ['Credential-Check': 1],
              message: "[Credential Scanner] No credentials detected."
          }
        }
      }
    }
  }
}
```

Set `SCANNER_URL` and `SCANNER_TOKEN` as Jenkins credentials. The `GERRIT_*` variables are injected automatically by the Gerrit Trigger plugin.

**Vote lifecycle on a change with findings:**

```
Jenkins runs scan  →  findings found
  Jenkins votes Credential-Check: -1  (with link to review UI)
  Developer opens UI, marks false positives
  Last FP resolved  →  scanner automatically votes Credential-Check: +1
```

### Generic pre-push hook

```bash
#!/bin/bash
# .git/hooks/pre-push
SCANNER_URL="http://your-scanner:8000"
TOKEN="$(cat ~/.credential-detector-token)"

DIFF=$(git diff HEAD~1 HEAD --unified=5)

RESULT=$(curl -s -X POST "$SCANNER_URL/api/v1/scan" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"commit_hash\": \"$(git rev-parse HEAD)\",
    \"repository\": \"$(git remote get-url origin)\",
    \"diffs\": [{\"file\": \"diff\", \"content\": $(echo "$DIFF" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}]
  }")

FINDINGS=$(echo "$RESULT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["total_findings"])')

if [ "$FINDINGS" -gt 0 ]; then
  SCAN_ID=$(echo "$RESULT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["scan_id"])')
  echo "Credential scan found $FINDINGS potential secret(s)."
  echo "Review at: $SCANNER_URL/../scan/$SCAN_ID"
  exit 1
fi
echo "No credentials detected."
```

---

## User management

```bash
# Create a developer
docker-compose exec -T backend uv run scripts/create_user.py <username> <password>

# Create a security team member (can approve false positives)
docker-compose exec -T backend uv run scripts/create_user.py <username> <password> security_team
```

---

## Project layout

```
.
├── .env                         # secrets (never commit)
├── .env.example                 # template
├── docker-compose.yml
├── backend/
│   ├── pyproject.toml           # uv-managed dependencies
│   ├── alembic/                 # DB migrations
│   ├── scripts/create_user.py
│   └── app/
│       ├── config.py            # loads .env via pydantic-settings
│       ├── main.py              # FastAPI app + CORS + routers
│       ├── api/
│       │   ├── auth_routes.py   # POST /auth/login, GET /auth/me
│       │   ├── scan.py          # POST /scan
│       │   ├── findings.py      # GET /scans, GET /scans/:id, PUT /findings/:id/false-positive
│       │   └── review.py        # GET /review, PUT /review/:id/approve|reject
│       ├── auth/auth.py         # JWT creation/verification, bcrypt hashing
│       ├── core/
│       │   ├── regex_engine.py  # 15 patterns + unified-diff parser
│       │   ├── llm_scanner.py   # OpenAI-compatible LLM client, concurrency-limited
│       │   └── gerrit.py        # async Gerrit REST vote (+1 when all findings resolved)
│       └── db/
│           ├── models.py        # User, Scan, Finding, FPRequest (SQLAlchemy)
│           └── crud.py          # all DB operations
└── frontend/
    └── src/
        ├── App.tsx              # router + auth provider
        ├── api/client.ts        # axios instance + all API calls
        ├── context/AuthContext.tsx
        ├── pages/
        │   ├── Login.tsx
        │   ├── Dashboard.tsx    # recent scans list
        │   ├── ScanResult.tsx   # findings + false-positive buttons
        │   └── ReviewQueue.tsx  # security team approval UI
        └── components/
            ├── FindingCard.tsx  # per-finding card with FP form
            ├── SeverityBadge.tsx
            └── Navbar.tsx
```
