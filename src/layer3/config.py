"""Layer 3 — Temporal Document Graph: Graph constants."""

from shared.constants import CLINICALBERT_MODEL  # do NOT re-define here

EMBEDDING_DIM          = 768
CO_OCCUR_WINDOW        = 0     # same sentence only — dissertation §3.8.3: "co-occurring in the same sentence"
MIN_ENTITIES_PER_GRAPH = 2     # skip patient if fewer than 2 entities found
GRAPH_SAVE_FORMAT      = "pt"
