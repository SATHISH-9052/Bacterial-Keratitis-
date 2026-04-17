import os
import torch
import timm
from torchvision import models

from config.settings import MODEL_DIR, DEVICE

# -------------------------
# DenseNet
# -------------------------
def load_densenet():
    model = models.densenet121(pretrained=False)
    model.classifier = torch.nn.Linear(
        model.classifier.in_features, 3
    )

    model_path = os.path.join(MODEL_DIR, "densenet121_model_best.pth.tar")

    checkpoint = torch.load(model_path, map_location=DEVICE)
    state_dict = checkpoint.get("state_dict", checkpoint)
    model.load_state_dict(state_dict, strict=False)

    model.eval()
    return model.to(DEVICE)


# -------------------------
# EfficientNet
# -------------------------
def load_efficientnet():
    model = timm.create_model(
        "efficientnet_b0",
        pretrained=False,
        num_classes=3
    )

    model_path = os.path.join(MODEL_DIR, "efficientnet_b0_model_best.pth.tar")

    checkpoint = torch.load(model_path, map_location=DEVICE)
    state_dict = checkpoint.get("state_dict", checkpoint)
    model.load_state_dict(state_dict, strict=False)

    model.eval()
    return model.to(DEVICE)


# -------------------------
# LOAD MODELS ONCE
# -------------------------
model_dense = load_densenet()
model_eff = load_efficientnet()
