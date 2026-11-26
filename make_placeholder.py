"""Generate an UNTRAINED PLACEHOLDER checkpoint at models/best_readmission_model.pt.

Random Xavier-init weights in the real ClinicalGraphSAGE + ReadmissionHead
architecture shape — NOT a trained model. Lets the API/dashboard run
end-to-end (Layers 1-3 and 5 are real) without a 503, while scores from
Layer 4 stay meaningless until you supply your real trained checkpoint.
See models/README.md.
"""
import sys
import torch
from pathlib import Path

sys.path.insert(0, "src")
from layer4.graph_model import ClinicalGraphSAGE
from layer4.readmission_head import ReadmissionRiskModel

torch.manual_seed(42)
graph_encoder = ClinicalGraphSAGE()
model = ReadmissionRiskModel(graph_encoder)

Path("models").mkdir(exist_ok=True)
torch.save({
    "epoch": 0,
    "model_state_dict": model.state_dict(),
    "optimizer_state_dict": None,
    "val_auroc": 0.0,
    "train_loss": 0.0,
    "NOTE": "UNTRAINED PLACEHOLDER — random weights, not a real model.",
}, "models/best_readmission_model.pt")

print("Placeholder checkpoint written to models/best_readmission_model.pt")
