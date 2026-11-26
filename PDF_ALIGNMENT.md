# PDF-to-Repository Alignment Notes

This repository was reviewed against the supplied M.Sc. project report (`Chatra.pdf`). The following corrections were made so the implementation and repository documentation do not claim functionality that is absent from the report.

## Corrected implementation mismatches

1. **Layer 2 relation extraction**
   - Removed the repository's LoRA/PEFT dependency and LoRA-only loading path.
   - Relation extraction now loads a standard ClinicalBERT sequence-classification model.
   - Relation JSON uses the report's `relation_type`, `head`, `tail`, and `confidence` terminology.

2. **Layer 3 node initialisation**
   - Visit and patient node features are now zero-initialised 768-dimensional vectors, matching the methodology description.

3. **Layer 3 metadata**
   - Added `name_index` to graph metadata so Layer 5 can resolve human-readable entity names as described in the report.

4. **Layer 4 architecture**
   - The GNN now uses `BatchNorm1d` after SAGEConv layers, matching the report's stated batch-normalisation configuration.
   - A singleton-node safety guard prevents undefined batch statistics when a graph contains only one entity.

5. **Layer 5 report format**
   - Removed repository wording implying SHAP, BioGPT, counterfactual generation, or RAG.
   - Report generation now uses the documented L2-norm importance proxy and the fixed plain-English template.
   - JSON fields align with the report: `patient_id`, `predicted_risk`, `risk_level`, `top_entities`, and `summary`.

6. **Dependencies**
   - Removed PEFT/LoRA, SHAP, ROUGE-L, BERTScore, and BioGPT-specific dependency claims.
   - Added `dateparser`, which is actually imported by the temporal normalisation implementation.

7. **Repository hygiene**
   - Removed generated caches, graph-build caches, bulk processed outputs, and large raw dataset copies from the distributable repository.
   - Kept source code, tests, sample notes, label metadata, and generated-output placeholders.

## Important methodological note

The supplied report states that MTSamples has no verified 30-day readmission outcomes and that heuristic proxy labels were used. The reported AUROC therefore documents performance under weak supervision and should not be represented as clinically validated performance.
