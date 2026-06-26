# Resume Screener

A recruiter-facing AI resume screener with a polished dashboard, resume parsing, and role matching.

## Run locally

Backend:

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

Open `http://localhost:5173`.

## Copy to Desktop folder

If you want to place this project into:

`C:\Users\MANSI A PRABHU\OneDrive\Desktop\ai resume screener`

run:

```powershell
robocopy ".\resume-screener" "C:\Users\MANSI A PRABHU\OneDrive\Desktop\ai resume screener" /E /XD node_modules dist __pycache__ .venv /XF *.pyc *.db
```
