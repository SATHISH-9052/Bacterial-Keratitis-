import os
import torch

BOT_TOKEN = "8314692549:AAGyM1GvNXFmY37X3wJB9-GXkG9P0a_Esr0"
UPLOAD_DIR = "images/uploads"
DB_PATH = "history.db"

CLASS_NAMES = ["keratitis", "normal", "other"]
EYE_CLASSES = ["eye", "non_eye"]
EYE_CONF_THRESHOLD = 0.75

FEEDBACK_BASE_DIR = "feedback_dataset"
FEEDBACK_TYPES = ["correct", "incorrect", "uncertain"]
CLASSES = ["keratitis", "normal", "other"]

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

