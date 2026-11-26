# CHARTA frontend

React + TypeScript + Tailwind CSS (Vite). Standalone project — runs in its own
terminal, separate from the FastAPI backend.

```powershell
npm install        # first time only
npm run dev        # http://localhost:5173
```

The dev server proxies `/health`, `/predict`, `/predictions` to the backend at
`http://localhost:8000` (see `vite.config.ts`), so start the backend first:

```powershell
# from the repo root, in another terminal
python -m uvicorn api.main:app --port 8000
```

Production build (optional — lets the backend serve the UI by itself on :8000):

```powershell
npm run build      # outputs to frontend/dist
```
