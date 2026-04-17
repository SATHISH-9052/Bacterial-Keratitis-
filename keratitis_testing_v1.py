"""
Keratitis Testing Script (Python 3.9 Compatible, Matches Your Folder Structure)
Test folder: data/val1/{keratitis, normal, other}
"""

import os
import pickle
from shutil import copyfile
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.transforms as transforms
import torchvision.models as models

import warnings
warnings.filterwarnings("ignore")


# ===========================================================
#  TEST ENTRY
# ===========================================================
def keratitis_test():

    model_names = ["densenet121", "resnet50", "inception_v3"]
    dataset_dir = "./data/val1"   # <-- YOUR EXACT FOLDER

    for model_name in model_names:
        print(f"\n========== Running Model: {model_name} ==========")

        args = SimpleNamespace()
        args.arch = model_name
        args.image_size = 224  # default size for all three models

        args, model, val_transforms = load_model_trained(args)

        resultset_dir = "./test_results"
        mk_result_dir(args, resultset_dir)

        keratitis_test_exec(args, model, val_transforms, dataset_dir, resultset_dir)


# ===========================================================
# Simple Namespace
# ===========================================================
class SimpleNamespace:
    pass


# ===========================================================
# Load Trained Model + Apply 3-class Custom Layers
# ===========================================================
def load_model_trained(args):

    normalize = transforms.Normalize(
        mean=[0.5765036, 0.34929818, 0.2401832],
        std=[0.2179051, 0.19200659, 0.17808074]
    )

    val_transforms = transforms.Compose([
        transforms.Resize((args.image_size, args.image_size), interpolation=Image.BICUBIC),
        transforms.ToTensor(),
        normalize,
    ])

    print(f"=> Loading model: {args.arch}")

    # ----- MODEL SELECTION -----
    if args.arch == "densenet121":
        model = models.densenet121(pretrained=True)
        num_ftrs = model.classifier.in_features
        model.classifier = nn.Linear(num_ftrs, 3)

    elif args.arch == "resnet50":
        model = models.resnet50(pretrained=True)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, 3)

    elif args.arch == "inception_v3":
        model = models.inception_v3(pretrained=True, aux_logits=True)
        model.fc = nn.Linear(model.fc.in_features, 3)
        model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, 3)
        model.aux_logits = False

    else:
        raise ValueError("Unknown architecture.")

    # ----- LOAD CHECKPOINT -----
    ckpt_path = f"./{args.arch}_model_best.pth.tar"
    if not os.path.exists(ckpt_path):
        print(f"[SKIP] No checkpoint for {args.arch}")
        return args, None, val_transforms

    checkpoint = torch.load(ckpt_path, map_location="cpu")
    state_dict = checkpoint.get("state_dict", checkpoint)
    model.load_state_dict(state_dict, strict=False)

    model.eval()
    print("Loaded checkpoint:", ckpt_path)

    return args, model, val_transforms


# ===========================================================
# Create result folders
# ===========================================================
def mk_result_dir(args, base_dir):

    base_dir = os.path.join(base_dir, args.arch)
    categories = [
        "normal_keratitis", "normal_other",
        "keratitis_normal", "keratitis_other",
        "other_normal", "other_keratitis"
    ]

    os.makedirs(base_dir, exist_ok=True)
    for c in categories:
        os.makedirs(os.path.join(base_dir, c), exist_ok=True)


# ===========================================================
# Perform Testing
# ===========================================================
def keratitis_test_exec(args, model, val_transforms, testdata_dir, resultset_dir):

    if model is None:
        print("Skipping (model not loaded)")
        return

    device = torch.device("cpu")
    model.to(device)

    result_dir = os.path.join(resultset_dir, args.arch)
    valid_ext = ('.jpg', '.jpeg', '.png', '.bmp', '.tif')

    print("Testing folder:", testdata_dir)

    class_names = ["keratitis", "normal", "other"]
    confusion = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]

    for true_label, class_name in enumerate(class_names):

        folder = os.path.join(testdata_dir, class_name)
        if not os.path.exists(folder):
            print("Missing folder:", folder)
            continue

        img_list = [f for f in os.listdir(folder) if f.endswith(valid_ext)]

        for img in img_list:
            path = os.path.join(folder, img)

            image = Image.open(path).convert("RGB")
            tensor = val_transforms(image).unsqueeze(0).to(device)

            output = model(tensor)
            prob = F.softmax(output, dim=1)
            pred_label = torch.argmax(prob, dim=1).item()

            # Update confusion matrix
            confusion[true_label][pred_label] += 1

            # Save misclassified images
            if true_label != pred_label:
                dest = f"{class_names[true_label]}_{class_names[pred_label]}"
                copyfile(path, os.path.join(result_dir, dest, img))

    # -------- PRINT CONFUSION MATRIX ----------
    print("\nConfusion Matrix:")
    for row in confusion:
        print(row)

    # Save matrix
    with open(os.path.join(result_dir, f"{args.arch}_confusion.txt"), "w") as f:
        for row in confusion:
            f.write(str(row) + "\n")


# ===========================================================
# RUN TESTING
# ===========================================================
if __name__ == "__main__":
    keratitis_test()py.bot.py
