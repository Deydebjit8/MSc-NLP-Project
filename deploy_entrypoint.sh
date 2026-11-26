#!/bin/sh
set -eu

CHECKPOINT="${MODEL_CHECKPOINT:-models/best_readmission_model.pt}"
INPUT_DIR="${INPUT_DIR:-data/raw/txt}"

if [ ! -f "$CHECKPOINT" ]; then
  echo "ERROR: trained readmission checkpoint not found: $CHECKPOINT" >&2
  echo "Mount your trained checkpoint into /app/CHARTA/models/best_readmission_model.pt" >&2
  exit 2
fi

if [ ! -d "$INPUT_DIR" ]; then
  echo "ERROR: input directory not found: $INPUT_DIR" >&2
  exit 2
fi

exec python run_pipeline.py --input "$INPUT_DIR"
