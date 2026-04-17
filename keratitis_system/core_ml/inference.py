import torch.nn.functional as F
from PIL import Image
from core_ml.models import model_dense, model_eff
from core_ml.transforms import transform
from config.settings import CLASS_NAMES

# -------------------------
# MODEL INFERENCE
# -------------------------
def run_model(image_path):
    image = Image.open(image_path).convert("RGB")
    tensor = transform(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        probs_dense = F.softmax(model_dense(tensor), dim=1)
        probs_eff = F.softmax(model_eff(tensor), dim=1)

        # Ensemble: average probabilities
        probs = (probs_dense + probs_eff) / 2
        confidence, pred = torch.max(probs, dim=1)

    label = CLASS_NAMES[pred.item()]
    conf = confidence.item()

    if conf < 0.60:
        risk = "Low"
    elif conf < 0.85:
        risk = "Medium"
    else:
        risk = "High"

    return label, conf, risk, pred.item()



