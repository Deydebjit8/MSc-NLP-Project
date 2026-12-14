# CHARTA — Explainable Clinical AI for Hospital Readmission Risk

**CHARTA** stands for Clinical Healthcare AI Readmission Tracking and Assessment Framework.

A five-layer pipeline that turns a clinical note into a 30-day readmission
risk score with an explanation, built around biomedical NLP, a patient
knowledge graph, and a graph neural network.

Based on the M.Sc. dissertation *"An Explainable Clinical AI Framework for
Hospital Readmission Risk Prediction Using Biomedical NLP, Knowledge Graphs,
and Graph Neural Networks."* `PDF_ALIGNMENT.md` documents where this
repository was corrected to match the dissertation exactly (architecture,
metrics terminology, and removed functionality the report does not claim).

| | |
|---|---|
| **Authors** | Debjit Dey, Shirshendu Sen |
| **Supervisor** | Sri Prabin Subba |
| **Institution** | Asutosh College, University of Calcutta (M.Sc. Computer Science) |
| **Period** | February 2026 – June 2026 |

> **Research prototype, not a clinical tool.** CHARTA is an academic project. Its readmission labels are heuristic proxies, so the results below are not clinically validated outcomes. Do not use it for patient care or clinical decisions. See [Limitations](#limitations).

## Pipeline

| Layer | What it does |
|---|---|
| 1 | Clinical text cleaning — encoding fixes, abbreviation expansion (40 terms), sentence segmentation |
| 2 | scispaCy NER (`en_ner_bc5cdr_md`) + MeSH/RxNorm entity linking + ClinicalBERT relation extraction |
| 3 | Patient knowledge graph (PyTorch Geometric `HeteroData`) — entity/visit/patient nodes, temporal + co-occurrence edges |
| 4 | `ClinicalGraphSAGE` (2-layer SAGEConv, 768→256→256) + `ReadmissionHead` → risk logit |
| 5 | L2-norm entity-importance proxy + fixed-template plain-English report |

## Reported results

From the dissertation. Each metric was measured on a different evaluation setup, so do not read them as one benchmark.

| Component | Result | Evaluation setup |
|---|---:|---|
| Named entity recognition | F1 0.777 | NCBI Disease |
| Relation extraction | Micro-F1 0.671 | BC5CDR |
| Entity linking | Acc@1 0.720 | Manual check, n = 40 |
| Readmission prediction | Test AUROC 0.8037 | MTSamples, heuristic proxy labels |
| Explanation coverage | 94.1% | Reports with at least 3 named clinical entities |

## Stack

- **Pipeline**: Python, PyTorch, PyTorch Geometric, scispaCy, ClinicalBERT
- **Backend**: FastAPI (API only, port 8000)
- **Frontend**: React + TypeScript + Tailwind CSS (Vite), standalone project in `frontend/` (dev server, port 5173)
- **Prediction history**: MySQL (SQLAlchemy + PyMySQL) — optional, best-effort; `/predict` works without it

## Runtime compatibility

- The repository's documented local range is **Python 3.11–3.13**; follow the installation order in [DEPLOYMENT.md](DEPLOYMENT.md).
- **Python 3.15 is not currently supported or verified for the full CHARTA stack.** spaCy 3.8.18 now publishes CPython 3.15 wheels, but the project's compiled `nmslib-metabrainz` dependency (2.1.3) publishes wheels only through CPython 3.12. Python 3.15 would require a compatible build or replacement for that dependency, followed by full installation and runtime testing.

## Running it

See **[DEPLOYMENT.md](DEPLOYMENT.md)** — Docker (API + MySQL together) or
local Python (Windows PowerShell steps included). You need a trained
checkpoint at `models/best_readmission_model.pt` (see `models/README.md`,
or run `python make_placeholder.py` for an untrained one to test the
pipeline end-to-end); without one the API returns `503` and the batch
pipeline exits with an error, both on purpose rather than failing silently.

Backend and frontend run separately, in two terminals:

```bash
# Terminal 1 — backend (repo root)
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — frontend
cd frontend
npm install     # first time only
npm run dev
```

Then open http://localhost:5173 — paste a clinical note or upload a `.txt`
file and click "Run CHARTA" for risk score, risk level, top contributing
entities, and a generated report. A History tab lists past predictions from
MySQL, if configured. `/docs` has the OpenAPI schema.

## Batch mode

```bash
python run_pipeline.py --input data/raw/txt
```

Runs every layer in sequence over a folder of notes, each layer handing off
to the next via files on disk (dissertation §3.4), matching `run_layer1.py`
… `run_layer5.py` if you want to run or test one layer at a time.

## Tests

```bash
pytest
```

Unit tests per layer in `tests/`, with sample notes in `tests/sample_data/`.

## Repository layout

```
src/layer1..layer5/   pipeline stages (see table above)
src/shared/           shared constants/schema/utils
api/                  FastAPI app (single-note inference + MySQL history)
api/db.py             SQLAlchemy models + best-effort prediction persistence
frontend/             React + TypeScript + Tailwind app (separate Node project, own terminal)
run_layer*.py          run one layer standalone
run_pipeline.py        run all five layers over a folder
make_placeholder.py    untrained-weights checkpoint, for testing without a trained model
scripts/               dataset prep (MTSamples, OpenI)
tests/                 pytest suite
```

## Limitations

- MTSamples has no verified hospital readmission outcomes. The readmission labels come from heuristics over document metadata, so the AUROC measures agreement with those proxy labels, not real patient outcomes.
- The data are open-access (MTSamples, and OpenI IU-XRay for dataset preparation), not hospital records.
- Explanations are an L2-norm entity-importance proxy plus a fixed text template. They are not causal explanations.
- A placeholder checkpoint (`make_placeholder.py`) has untrained weights and exists only to test the pipeline. It is not a trained model.
- Not validated for clinical use.

## License

No license file has been added yet, so all rights remain with the authors.
