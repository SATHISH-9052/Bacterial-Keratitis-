from validation.eye_validator import validate_eye_image
from core_ml.inference import run_model
from explainability.gradcam import generate_gradcam
from database.db import save_history


def run_screening(image_path, health_id=None):
    """
    Runs AI screening ONLY when patient uploads image.
    No RBAC. No staff. No audit logs.
    """

    # -------- STAGE 0: Eye validation --------
    is_eye, eye_conf = validate_eye_image(image_path)
    if not is_eye:
        return {
            "error": "Invalid eye image",
            "confidence": eye_conf
        }

    # -------- STAGE 1: Disease screening --------
    label, confidence, risk, class_idx = run_model(image_path)

    if confidence < 0.50:
        return {
            "error": "Low confidence prediction",
            "confidence": confidence
        }

    # -------- GRAD-CAM --------
    gradcam_path = generate_gradcam(image_path, class_idx)

    # -------- SAVE HISTORY (OPTIONAL / YOUR EXISTING LOGIC) --------
    if health_id:
        save_history(
            health_id=health_id,
            condition=label,
            confidence=confidence,
            risk=risk
        )

    return {
        "prediction": label,
        "confidence": confidence,
        "risk": risk,
        "gradcam_path": gradcam_path
    }
