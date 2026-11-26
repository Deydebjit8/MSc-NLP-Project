"""Layer 2 — Clinical NLP Extraction: ClinicalBERT CID relation extraction."""

import logging
from collections import defaultdict
from itertools import combinations

from layer2.config import CLINICALBERT_MODEL, RELATION_THRESHOLD

logger = logging.getLogger(__name__)


def load_relation_model():
    """Load the ClinicalBERT sequence-classification model used for CID relations."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(CLINICALBERT_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(
        CLINICALBERT_MODEL, num_labels=2
    )
    model.eval()
    return tokenizer, model


def extract_relations(sentences: list[str], entities: list[dict], tokenizer=None, model=None) -> list[dict]:
    """Extract Chemical-Induced Disease (CID) relations for same-sentence pairs."""
    if tokenizer is None or model is None:
        logger.warning("ClinicalBERT relation model unavailable; returning no relations.")
        return []

    entities_by_sent = defaultdict(list)
    for ent in entities:
        entities_by_sent[ent["sentence_idx"]].append(ent)

    relations = []
    import torch

    for sent_idx, sent_entities in entities_by_sent.items():
        if len(sent_entities) < 2:
            continue
        sentence = sentences[sent_idx]
        for e1, e2 in combinations(sent_entities, 2):
            chemical, disease = (e1, e2) if e1.get("label") == "CHEMICAL" else (e2, e1)
            if chemical.get("label") != "CHEMICAL" or disease.get("label") != "DISEASE":
                continue
            input_text = (f"[E1] {chemical['text']} [/E1] {sentence} "
                          f"[E2] {disease['text']} [/E2]")
            inputs = tokenizer(input_text, return_tensors="pt", truncation=True, max_length=512)
            with torch.no_grad():
                logits = model(**inputs).logits
            probs = torch.softmax(logits, dim=-1)[0]
            label = int(torch.argmax(probs).item())
            confidence = float(probs[label].item())
            if label == 1 and confidence >= RELATION_THRESHOLD:
                relations.append({
                    "relation_type": "CID",
                    "head": chemical["text"],
                    "tail": disease["text"],
                    "confidence": confidence,
                    "sentence_idx": sent_idx,
                })
    return relations
