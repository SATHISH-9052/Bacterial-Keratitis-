import sys
import os

# Add keratitis_bot to Python path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KERATITIS_BOT_DIR = os.path.join(BASE_DIR, "..", "keratitis_bot")

sys.path.append(KERATITIS_BOT_DIR)

# Import your EXISTING ML logic
from bot import (
    validate_eye_image,     # Stage 0
    predict_disease         # Stage 1
)

def run_keratitis_screening(image_path):
    """
    Wrapper for hospital system.
    Does NOT change ML logic.
    """

    # -------- Stage 0 --------
    is_eye, eye_conf = validate_eye_image(image_path)
    if not is_eye or eye_conf < 0.75:
        return {
            "status": "rejected",
            "reason": "Invalid eye image"
        }

    # -------- Stage 1 --------
    result = predict_disease(image_path)

    confidence = result["confidence"]
    prediction = result["prediction"]

    if confidence < 0.50:
        return {
            "status": "rejected",
            "reason": "Low confidence"
        }

    # Risk logic (unchanged)
    if confidence < 0.60:
        risk = "Low"
    elif confidence <= 0.85:
        risk = "Medium"
    else:
        risk = "High"

    return {
        "status": "success",
        "prediction": prediction,
        "confidence": confidence,
        "risk": risk
    }
