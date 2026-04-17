import cv2
import numpy as np
import torch
from core_ml.models import model_dense
from core_ml.transforms import transform
from config.settings import DEVICE

# -------------------------
# GRAD-CAM GENERATION
# -------------------------
def generate_gradcam(image_path, class_idx):
    image = cv2.imread(image_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    img_resized = cv2.resize(image, (224, 224))

    img_tensor = transform(Image.fromarray(img_resized)).unsqueeze(0).to(DEVICE)
    img_tensor.requires_grad = True

    model_dense.zero_grad()
    output = model_dense(img_tensor)
    score = output[0, class_idx]
    score.backward()

    pooled_grads = torch.mean(gradients, dim=[0, 2, 3])

    for i in range(activations.shape[1]):
        activations[:, i, :, :] *= pooled_grads[i]

    heatmap = torch.mean(activations, dim=1).squeeze()
    heatmap = np.maximum(heatmap.detach().cpu().numpy(), 0)
    heatmap /= heatmap.max()

    heatmap = cv2.resize(heatmap, (image.shape[1], image.shape[0]))
    heatmap = np.uint8(255 * heatmap)
    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

    superimposed_img = cv2.addWeighted(image, 0.6, heatmap, 0.4, 0)

    cam_path = image_path.replace(".jpg", "_gradcam.jpg")
    cv2.imwrite(cam_path, cv2.cvtColor(superimposed_img, cv2.COLOR_RGB2BGR))

    return cam_path



