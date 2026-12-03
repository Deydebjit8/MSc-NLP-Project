# Deployment

Two ways to run CHARTA: Docker (simplest if Docker Desktop works on your
machine), or a local Python virtual environment (if it doesn't).

## Required runtime artifact

Both paths need a trained checkpoint at `models/best_readmission_model.pt`.
It is git-ignored — you must supply it yourself. Without one:

```powershell
python make_placeholder.py
```

generates an **untrained placeholder** (random weights, real architecture)
so the system runs end-to-end — Layers 1-3 and 5 are real, only Layer 4's
score is meaningless until you supply your actual trained checkpoint. See
`models/README.md`. Without any checkpoint at all, `/predict` returns `503`
and the batch pipeline exits with code `2`.

## Prediction history (MySQL)

`/predict` and `/predict/upload` best-effort-save every result to a MySQL
`predictions` table; `/predictions` lists recent history for the dashboard's
History tab. This is a deployment-layer addition, not part of the
dissertation pipeline (Layers 1-5 stay file-to-file per §3.4) — if MySQL is
unreachable, predicting still works, you just don't get history. Connection
string: `DATABASE_URL` env var, default
`mysql+pymysql://charta:charta@mysql:3306/charta` (matches the `mysql`
service in `docker-compose.yml`).

---

## Option A — Docker

Requires Docker Desktop running (tray icon present, whale not animating = ready).

```bash
# batch pipeline: processes every file in data/raw/txt/
docker compose up --build charta

# backend API + MySQL (starts mysql first, waits for it to be healthy)
docker compose up --build api
```

API docs: http://localhost:8000/docs
The Docker image is backend-only — run the frontend with `npm run dev` in
`frontend/` (see Option B, Terminal 2), or build it and mount `frontend/dist`.
MySQL data persists in the `charta-mysql-data` Docker volume across restarts;
`docker compose down -v` wipes it.

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "Patient has hypertension and takes lisinopril.", "patient_id": "demo1"}'
```

Place your checkpoint at `./models/best_readmission_model.pt` on the host —
it's bind-mounted read-only into both containers.

---

## Option B — Local Python (no Docker)

### Supported versions

- **Python 3.11-3.13** is the documented local range for this repository. Python 3.15 is not verified for the full dependency stack: spaCy 3.8.18 publishes CPython 3.15 wheels, but `nmslib-metabrainz` 2.1.3 publishes prebuilt wheels only through CPython 3.12. A Python 3.15 setup would need a compatible build or replacement for that compiled dependency, followed by full runtime tests. Check with `python check_env.py`.
- **Node.js 20.19+** (22 LTS or 26 fine).
- **MariaDB 10.4+** (XAMPP's 10.4.32 OK) or MySQL 8. Run `setup_mariadb.sql` once; default `DATABASE_URL` is `mysql+pymysql://charta:charta@localhost:3306/charta`.

### 1. Python version matters

Use **Python 3.11-3.13**, as documented for this repository. The project installs `scispacy==0.5.5` and its matching 0.5.4 model with `--no-deps` to retain the documented spaCy 3.8 setup. `nmslib-metabrainz` 2.1.3 has prebuilt wheels through CPython 3.12; Python 3.13 may require a source build depending on your platform. Python 3.15 is not verified because this compiled dependency has no published CPython 3.15 wheel. Check what's installed with `py --list` and select a documented version; otherwise install one from python.org.

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
```

If activation fails with a PSSecurityException / UnauthorizedAccess error
(PowerShell execution policy), run this first, then retry activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. Install dependencies — in this order

`requirements.txt` first, **then** scispaCy and its model, both with `--no-deps` (their metadata caps spaCy below 3.8, but spaCy 3.8 is required for Python 3.13 and works; if you see a version warning when loading the model, ignore it). Installing the model
before `uvicorn` and friends are present will leave you with
`No module named uvicorn` later.

```powershell
pip install -r requirements.txt
pip install --no-deps scispacy==0.5.5
pip install --no-deps "https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz"
```

That scispaCy URL is a public file on Amazon S3 — no AWS account needed, it's
just where the file is hosted.

`torch` and `torch_geometric` (CPU build) are large; that's expected, no GPU
needed for inference. If `torch_scatter`/`torch_sparse` fail to install from
PyPI on Windows, grab a matching wheel from
https://data.pyg.org/whl/ for your exact torch + Python version.

### 3. Run it — backend and frontend in two terminals

**Terminal 1 — backend** (repo root, venv active):

```powershell
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

**Terminal 2 — frontend** (needs Node.js 20+ installed, https://nodejs.org):

```powershell
cd frontend
npm install        # first time only
npm run dev
```

Open http://localhost:5173 — paste a clinical note or upload a `.txt` file,
click "Run CHARTA". The dev server proxies API calls to the backend on :8000,
so start Terminal 1 first.

Tesseract (OCR, for image input) is optional — the dashboard's text-note and
`.txt`-upload path doesn't need it. If `pdfplumber`/`cv2` fail to import on a
locked-down Windows machine (Smart App Control / WDAC blocking a compiled
DLL), that's fine: PDF/image ingestion imports lazily and only breaks the
PDF/image upload path, not text notes.

Without Docker you also need MySQL yourself if you want history (the API
works fine without it — `/predict` just skips saving):

- Install MySQL (or MariaDB) locally, or run just the `mysql` container:
  `docker compose up -d mysql`.
- Create a database/user matching your `DATABASE_URL`, or set
  `DATABASE_URL=mysql+pymysql://charta:charta@localhost:3306/charta` to
  match the Docker service's credentials if you started it that way.
- Set the env var in the backend terminal before running uvicorn:
  ```powershell
  $env:DATABASE_URL = "mysql+pymysql://charta:charta@localhost:3306/charta"
  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
  ```

### Batch mode (no API)

```powershell
python run_pipeline.py --input data\raw\txt
```

### Single-process mode (optional)

If you'd rather run one terminal: build the frontend once, and the backend
serves it from `frontend/dist` at http://localhost:8000/.

```powershell
cd frontend
npm install
npm run build
cd ..
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

---

## What's real vs. placeholder

Layers 1 (text cleaning), 2 (NER/linking/relation extraction), 3 (graph
build), and 5 (explanation/report) run the actual dissertation pipeline
against whatever checkpoint is loaded. Layer 4's *score* is only meaningful
once `models/best_readmission_model.pt` is your real trained checkpoint —
see `models/README.md`.
