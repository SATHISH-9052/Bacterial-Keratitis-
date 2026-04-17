import os
import shutil
from config.settings import FEEDBACK_BASE_DIR

def copy_image_to_feedback_dataset(image_path, feedback, predicted_class):
    dest_dir = os.path.join(
        FEEDBACK_BASE_DIR,
        feedback,
        predicted_class
    )

    if not os.path.exists(image_path):
        return

    filename = os.path.basename(image_path)
    dest_path = os.path.join(dest_dir, filename)

    # avoid overwrite
    if not os.path.exists(dest_path):
        shutil.copy(image_path, dest_path)

