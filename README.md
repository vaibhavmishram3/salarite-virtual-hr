# Salarite Virtual HR + ATS

A small, full-stack HR operations workspace with role-based accounts, task assignment and progress tracking, live task updates, interview scheduling, and a basic local chat interview demo.

## Features

- Employer and Virtual HR demo accounts with JWT authentication and bcrypt password hashes.
- Employer task assignment, priority and deadline management; HR-only task visibility and progress updates.
- SQLite persistence and task update activity history.
- FastAPI WebSocket broadcasts for task creation, edits, deletion, and progress updates. The dashboard reconnects after disconnects.
- Interview scheduling for Chat, Voice, and Video modes. Chat is a local demo; Voice and Video are explicitly placeholders.
- Responsive React dashboard with task, interview, detail, and profile screens.
- OpenAPI documentation at `http://localhost:8000/docs`.

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Employer | `employer@salarite.com` | `Employer@123` |
| Virtual HR | `hr@salarite.com` | `HR@123456` |

The backend seeds these accounts, sample tasks, and an upcoming interview on its first startup. SQLite data is stored at `backend/salarite.db` by default.

## Run on Windows (PowerShell)

Open two PowerShell windows in the project folder.

### FastAPI

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# Local defaults work without a .env; .env.example contains production values.
python -m uvicorn app.main:app --reload
```

The API listens at `http://localhost:8000`; Swagger UI is at `/docs`.

### React + Vite

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Optional frontend settings can be placed in `frontend/.env.local`:

```dotenv
VITE_API_BASE_URL=http://localhost:8000/api
```

## Production notes

Set a private random `SECRET_KEY`, `DATABASE_URL`, `ACCESS_TOKEN_EXPIRE_MINUTES`, and `FRONTEND_ORIGINS` in the backend environment. Set VITE_API_BASE_URL to the deployed API URL; the frontend derives its WebSocket URL from that value. Serve the Vite production build with `npm run build` and a static host or reverse proxy. Use HTTPS/WSS in production. For multi-instance deployments, replace in-process WebSocket fan-out with a shared pub/sub service and use a managed relational database. The demo chat messages are not persisted or transmitted to a candidate; external voice/video integrations are not included.

## Repository layout

```text
backend/app/       FastAPI, auth, SQLAlchemy models and API routes
frontend/src/      React UI, auth context, API client and styles
```

## Deploy with Render and Vercel

### Render backend

Create a Render Web Service from this repository with:

- Root Directory: backend
- Build Command: pip install -r requirements.txt
- Start Command: python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
- Health Check Path: /health

Set these environment variables in Render (do not commit them):

- APP_ENV=production
- DATABASE_URL=sqlite:////var/data/salarite.db
- SECRET_KEY: generate locally with python -c "import secrets; print(secrets.token_urlsafe(48))" and enter the result in Render.
- FRONTEND_ORIGINS=https://your-app.vercel.app (comma-separated to allow additional exact origins).
- BOOTSTRAP_EMPLOYER_EMAIL and BOOTSTRAP_EMPLOYER_PASSWORD: set a new employer account for first startup (password must be at least 12 characters). Remove the password variable after the first successful boot. Production startup skips demo accounts and sample records.

Attach a persistent disk mounted at /var/data; otherwise SQLite writes are lost on deploy/restart because Render's default filesystem is ephemeral. Persistent disks require a paid Render service. SQLite is suitable for a single service instance; do not scale this API horizontally while using a local SQLite file. Back up the database file before migrations or service changes.

Render supplies PORT (default 10000). The start command binds Uvicorn to 0.0.0.0:$PORT. Set Render's health check path to /health.

### Vercel frontend

Create a Vercel project from the same repository:

- Root Directory: frontend
- Framework Preset: Vite
- Build Command: npm run build
- Output Directory: dist

Set VITE_API_BASE_URL=https://your-api.onrender.com/api in Vercel Project Settings for Production (and Preview if needed), then redeploy. The frontend derives wss:// for its task WebSocket from the HTTPS API URL. frontend/vercel.json enables React Router deep links.

After both services deploy, replace the sample Vercel domain in Render's FRONTEND_ORIGINS with the actual frontend origin and redeploy the backend. Set the production URL without a trailing slash.

Reference: https://render.com/docs/web-services, https://render.com/docs/disks, https://vercel.com/docs/frameworks/frontend/vite
