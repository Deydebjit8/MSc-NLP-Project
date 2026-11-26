# models/

This directory is git-ignored (`models/*` in `.gitignore`) except for this file —
checkpoints are binaries and don't belong in version control.

## Required file

```
models/best_readmission_model.pt
```

The API (`api/main.py`) and `run_layer4.py` / `run_pipeline.py` both load this
path by default (override with the `MODEL_CHECKPOINT` env var, see
`docker-compose.yml`). Without it:

- `/health` reports `"checkpoint_present": false`
- `/predict` and `/predict/upload` return `503`
- `python run_pipeline.py` / `deploy_entrypoint.sh` exit with code `2`

## What goes here

Your real checkpoint, trained with `src/layer4/trainer.py`, saved as:

```python
torch.save({
    "model_state_dict": model.state_dict(),
    "optimizer_state_dict": optimizer.state_dict(),
    "epoch": epoch,
    "val_auroc": val_auroc,
}, "models/best_readmission_model.pt")
```

`ClinicalGraphSAGE` (768→256→256, BatchNorm1d, dropout 0.3) + `ReadmissionHead`
(256→128→1), per dissertation §3.9–3.10.

## Placeholder checkpoint (optional, for demoing the system end-to-end)

If you don't have a trained checkpoint yet but want to confirm the pipeline
runs without a 503, generate an **untrained placeholder** — random Xavier-init
weights in the correct architecture shape, not a trained model:

```bash
python make_placeholder.py
```

The `"NOTE"` key is what the API's `/health` and `/predict` responses check
to flag `"checkpoint_is_untrained_placeholder": true` and show the red banner
in the dashboard. Risk scores from this checkpoint are noise — only useful to
confirm Layers 1–3 and 5 (extraction, graph build, report generation) work.
