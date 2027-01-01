# HR Integrated Feedback System

A full-stack complaint management platform built for manufacturing plant environments. Employees submit complaints anonymously, HR manages the lifecycle, vendors respond to assigned cases, and management gets AI-powered analytics — all in one system.

---

## Live Demo

| Service | URL |
|---|---|
| Frontend | [hrfeedbacksystem.vercel.app](https://hrfeedbacksystem.vercel.app) |
| Backend API Docs | [hr-feedback-system-1.onrender.com/docs](https://hr-feedback-system-1.onrender.com/docs) |

> Note: The backend runs on Render's free tier and may take ~30 seconds to wake up on first request after inactivity.

---

## Overview

The system handles the full complaint lifecycle:

```
Employee submits → HR reviews → Vendor assigned → Vendor responds →
Admin approves → Superadmin final approval → Resolved → Employee notified
```

All actions are logged. Employees can track their complaint status at any time with no account. The reference ID (e.g. `CN-007`) shows only the status, because it is easy to guess. The private link they get after submitting also shows the HR reply, files and history.

---

## Features

### Employee (Public — no login)
- Submit complaints across 4 categories: Canteen, Locker, ESD, Transportation
- Upload photos/videos as evidence (JPG, PNG, MP4, MOV — up to 20MB each)
- Receive a reference ID and tracking link after submission
- Track live complaint status, HR replies, and full activity timeline

### Admin Portal
- Role-scoped dashboard — admin sees own plant only, superadmin sees all plants
- Complaint list with filter, search, sort, pagination, and CSV export
- Urgent queue with grouped urgency levels and next-action cues
- Status management, priority override, vendor assignment
- Send formal replies to employees (visible on their tracking page)
- AI-powered tools: auto-classify, sentiment analysis, translate (EN/MS), draft reply
- 2-stage approval workflow: admin → superadmin
- Full audit log on every action

### Vendor Portal
- View assigned cases and attachments
- Submit responses with solution notes and photos
- Access via 30-day device token (no password required) or full login

### Analytics Dashboard (Superadmin)
- KPI metrics: resolution rate, avg resolution time, SLA breach %
- Trend charts (daily/weekly/monthly volume)
- Status breakdown, category performance, plant comparison
- Vendor reliability scoring
- Shift heatmap (Morning / Lunch / Tea Break / Dinner / Night)
- Sentiment analysis across complaints
- Anomaly detection — auto-flags volume spikes, overdue vendors, backlogs
- AI Root Cause Analysis — clusters complaint patterns using GPT-OSS 120B
- AI Insights — smart recommendations + 7-day workload forecast

### Notifications
- Email to employee on: submission, in-review, HR reply, resolved/closed
- Email to vendor on: case assigned (with deadline), SLA reminder, escalation
- All notifications via background tasks — never blocks API response

---

## Tech Stack

**Backend**
- Python 3.11, FastAPI (async)
- SQLAlchemy 2.0 async ORM, Alembic migrations
- PostgreSQL via Neon
- APScheduler — background anomaly detection job (every 30 min)
- Groq API — GPT-OSS 120B for AI features (free tier)
- Resend — transactional email
- Neon Object Storage (S3-compatible) — file uploads
- JWT authentication — httpOnly cookies, access + refresh tokens

**Frontend**
- React 18, TypeScript, Vite
- TanStack Query v5 — server state management
- Recharts — analytics charts
- Tailwind CSS + shadcn/ui

**Infrastructure**
- Backend: Render (free tier)
- Frontend: Vercel (free tier)
- Database + Storage: Neon (free tier)

---

## Project Structure

```
hr-feedback-system/
├── backend/
│   ├── app/
│   │   ├── models/          # SQLAlchemy models
│   │   ├── routers/         # FastAPI route handlers
│   │   ├── services/        # AI, storage, notifications
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── middleware/       # Auth dependencies
│   │   └── main.py
│   ├── alembic/             # DB migrations
│   ├── requirements.txt
│   ├── Procfile
│   └── runtime.txt
└── frontend/
    ├── src/
    │   ├── pages/           # Admin, Vendor, Public pages
    │   ├── components/      # Shared UI components
    │   ├── types/           # TypeScript interfaces
    │   ├── lib/             # API client, utilities
    │   └── context/         # Auth context
    └── vercel.json
```

---

## Roles

| Role | Access |
|---|---|
| **Public** | Submit complaint, see the status by reference ID, or everything by private link |
| **Admin** | Manage complaints for their plant, assign vendors, send replies |
| **Superadmin** | Full access across all plants, final approval, user management |
| **Vendor** | View assigned cases, submit responses |

---

## Local Development

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL on your computer, or a free [Neon](https://neon.com) project
- A Groq API key (free)

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:
```env
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

GROQ_API_KEY=your-groq-key

# Leave these out to keep uploads in the local folder backend/uploads
AWS_ENDPOINT_URL_S3=https://your-branch.storage.c-2.ap-southeast-1.aws.neon.tech
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_REGION=ap-southeast-1
STORAGE_BUCKET=hr-feedback

RESEND_API_KEY=your-resend-key
FROM_EMAIL=hr@yourdomain.com
FRONTEND_URL=http://localhost:5174
```

Run migrations and start:
```bash
alembic upgrade head
uvicorn app.main:app --reload
```

API docs available at `http://localhost:8000/docs`

### Frontend

```bash
cd frontend
npm install
```

```bash
npm run dev
```

The website sends `/api` to the backend on port 8000, see `vite.config.ts`.

---

## Deployment

All services used are completely free — no credit card required.

| Service | Platform | Free Tier |
|---|---|---|
| Backend | [Render](https://render.com) | 750 hrs/month, spins down after 15 min inactivity |
| Frontend | [Vercel](https://vercel.com) | Unlimited deployments |
| Database | [Neon](https://neon.com) | 1GB PostgreSQL, sleeps when idle and wakes by itself |
| File Storage | Neon Object Storage | 5GB |
| AI | Groq API | Free tier (GPT-OSS 120B) |

### Deploy Backend (Render)

1. Go to [render.com](https://render.com) → **New Web Service** → connect GitHub repo
2. Root directory: `backend`
3. Build command: `pip install -r requirements.txt && python -m alembic upgrade head && python seed_if_empty.py`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add all environment variables in the **Environment** tab (see `.env` template above)
6. Set `FRONTEND_URL` to a placeholder first — update after frontend is deployed
7. Copy the generated Render URL (e.g. `https://hr-feedback-backend.onrender.com`)

> Note: Free tier spins down after 15 minutes of inactivity. First request after idle takes ~30 seconds to cold start.

### Deploy Frontend (Vercel)

1. Go to [vercel.com](https://vercel.com) → **New Project** → import GitHub repo
2. Root directory: `frontend`
3. Framework preset: **Vite**
4. Put your Render address in `frontend/vercel.json`. The website passes `/api` on to it, so the login
   cookie belongs to the website and also works in Safari
5. Deploy → copy your Vercel URL

### Update CORS

After both are deployed, go back to Render → Environment → update:
```
FRONTEND_URL=https://your-app.vercel.app
```
Render will redeploy automatically.

### Database Migrations and Demo Data

Both are part of the build command. Every deploy brings the tables up to date, and a new
database also gets the demo accounts and complaints. A database with users is left alone.

Setting up Neon step by step: [docs/neon-setup.md](docs/neon-setup.md)

---

## API Endpoints

| Group | Prefix | Description |
|---|---|---|
| Public | `/api/submit` | Complaint submission |
| Public | `/api/track/{token}` | Complaint tracking |
| Auth | `/api/auth/` | Login, refresh, logout |
| Admin | `/api/admin/` | Complaint management, users, vendors |
| Superadmin | `/api/superadmin/` | Approvals, cross-plant access |
| Vendor | `/api/vendor/` | Assigned cases, responses |
| Analytics | `/api/analytics/` | 12 analytics endpoints |
| Uploads | `/api/upload/` | File upload to object storage |

Full interactive docs: `https://your-render-url.onrender.com/docs`

---

## What's Coming (v1.1)

- [ ] SLA auto-escalation scheduler — auto-escalates vendor-overdue complaints
- [ ] Reports module — AI-generated weekly summary reports
- [ ] WhatsApp notifications — architecture ready, pending Twilio/Meta API integration
- [ ] Departments management page
- [ ] Profile page

---

## Notes

- Email notifications are built and wired — requires `RESEND_API_KEY` and a verified sending domain
- AI features (classify, sentiment, translate, root cause, insights) use Groq's free API — no cost
- File storage uses the Neon free tier, 5GB
- The system is currently scoped to 4 complaint categories (Canteen, Locker, ESD, Transportation) matching Jabil's operational structure

---

*Built as part of an industrial HR operations improvement initiative.*
