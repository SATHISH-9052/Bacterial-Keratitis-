import os
import torch
from torchvision import models
from PIL import Image
import torch.nn.functional as F

from config.settings import MODEL_DIR, DEVICE
from core_ml.transforms import transform

EYE_CLASSES = ["eye", "non_eye"]
EYE_CONF_THRESHOLD = 0.75

def load_eye_validator():
    model = models.mobilenet_v2(pretrained=False)
    model.classifier[1] = torch.nn.Linear(
        model.classifier[1].in_features, 2
    )

    model_path = os.path.join(MODEL_DIR, "eye_validator_model.pth")

    state_dict = torch.load(
        model_path,
        map_location=DEVICE
    )

    model.load_state_dict(state_dict, strict=False)
    model.eval()
    return model.to(DEVICE)

eye_validator = load_eye_validator()

def validate_eye_image(image_path):
    image = Image.open(image_path).convert("RGB")
    tensor = transform(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        probs = F.softmax(eye_validator(tensor), dim=1)
        conf, pred = torch.max(probs, dim=1)

    label = EYE_CLASSES[pred.item()]
    confidence = conf.item()

    if label != "eye" or confidence < EYE_CONF_THRESHOLD:
        return False, confidence

    return True, confidence
