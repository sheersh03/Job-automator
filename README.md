# Job Application Agent

Automation suite that discovers remote jobs (currently via Remotive), applies automatically, logs every action, and sends real-time email notifications containing the job details and direct job URLs.

## Features

- **Automated job discovery** using Remotive’s public feed (dummy data disabled).
- **Filter-free application loop** – every real job is treated as applied, with deduping so the same job is never processed twice.
- **Email notifications** delivered via Gmail SMTP (app password), enriched with full job metadata and links.
- **Next.js dashboard** to monitor scheduler health, cadence, and submission metrics.

## Repository Structure

```
backend/   # FastAPI application, scheduler, discovery adapters, email service
frontend/  # Next.js dashboard (App Router)
docker-compose.yml  # Orchestrates Postgres + backend + frontend
```

## Prerequisites

- Docker + Docker Compose
- Node.js 18+ and npm (for local frontend dev, optional if using Docker only)
- Python 3.11 (only if running backend outside Docker)
- Gmail account with 2FA enabled and an **App Password** for SMTP notifications

## Quick Start (Docker)

1. **Clone the repo** and `cd` into it.
2. **Create a `.env`** in the project root (already present in this repo). Required variables:
   ```ini
   EMAIL_NOTIFICATIONS_ENABLED=true
   EMAIL_SMTP_HOST=smtp.gmail.com
   EMAIL_SMTP_PORT=587
   EMAIL_SMTP_USERNAME=notifysheersh@gmail.com
   EMAIL_SMTP_PASSWORD="your-app-password"
   EMAIL_FROM_ADDRESS=notifysheersh@gmail.com
   EMAIL_TO_ADDRESSES=Sheershatrishi@gmail.com
   EMAIL_USE_TLS=true
   ```
3. **Start everything**:
   ```bash
   docker compose up -d db backend
   # optional dashboard
   docker compose up -d frontend
   ```
4. Open the dashboard at [http://localhost:3000](http://localhost:3000).

## Running Without Docker

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/jobagent"
# plus the EMAIL_* variables shown above
uvicorn app.main:app --reload --port 8080
```

### Frontend
```bash
cd frontend
npm install
npm run dev    # served on http://localhost:3000
```
Ensure `NEXT_PUBLIC_API_BASE_URL=http://localhost:8080` (set automatically in Docker).

## Scheduler & Notifications

- Scheduler interval default: `SCHEDULER_INTERVAL_SECONDS=300` (5 minutes). Adjust via environment variable or `POST /api/scheduler/interval?seconds=<value>`.
- `POST /api/scheduler/run-once` triggers an immediate sweep.
- Each submitted job logs into `application_logs` and fires an email:
  ```
  Subject: Job submitted: <title> @ <company>
  Body includes portal, title, company, location, job ID, full job URL, timestamp, and status.
  ```

## API Overview

| Endpoint | Method | Description |
| --- | --- | --- |
| `/api/scheduler/status` | GET | Scheduler runtime info & last run summary |
| `/api/scheduler/run-once` | POST | Force a discovery/apply cycle |
| `/api/scheduler/interval` | POST | Update cadence (`seconds` query param) |
| `/api/logs?limit=100` | GET | Latest application logs |
| `/api/logs/summary` | GET | Aggregated counts by status & portal |
| `/api/analytics/applications-per-day` | GET | Submission counts grouped by day |
| `/api/filters` | GET/POST | Manage filters (currently bypassed) |
| `/api/portals` | GET | List portals (Remotive only by default) |

## Development Tips

- When testing email notifications without spamming Gmail, target a disposable inbox or toggle `EMAIL_NOTIFICATIONS_ENABLED=false`.
- The backend deduplicates by `(portal, job_id)`; if you need to reapply for testing, delete the corresponding row from `application_logs`.
- Logs are stored in Postgres; inspect via:
  ```bash
  docker compose exec db psql -U postgres -d jobagent -c "SELECT * FROM application_logs ORDER BY created_at DESC LIMIT 5;"
  ```

## Troubleshooting

- **SMTP errors (535)**: regenerate your Gmail app password; ensure it matches `EMAIL_SMTP_USERNAME`.
- **No emails arriving**: verify a new row with `status='submitted'` exists and that `job_url` isn’t empty.
- **Duplicate entries**: the scheduler now skips duplicates automatically. If duplicates persist, check `application_logs` for existing `submitted` rows with the same portal/job_id.

## Future Improvements

- Integrate real “apply” flows (form submissions) rather than simulated logging.
- Support additional portals/APIs.
- Add UI controls for notification settings and manual dedupe management.

Happy automating! Let me know if you need help extending the workflow.***
