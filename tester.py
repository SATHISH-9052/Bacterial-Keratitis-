#!/usr/bin/env python3
"""
tester.py - Unified testing tool for Keratitis project (Python 3.9 compatible)

Usage examples:
  # Single image
  python tester.py --img path/to/image.jpg --arch densenet121

  # Folder (expects subfolders 'keratitis','normal','other')
  python tester.py --folder data/val1 --arch resnet50 --save-dir test_results

Notes:
  - Supports: densenet121, resnet50, inception_v3
  - Works on CPU or GPU automatically
  - If a checkpoint named <arch>_model_best.pth.tar exists it will be loaded (strict=False),
    otherwise uses torchvision pretrained weights as fallback.
"""

import os
import argparse
import csv
import shutil
from pathlib import Path
from PIL import Image

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as transforms

import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, classification_report

# ----------------------
# CLI
# ----------------------
def parse_args():
    p = argparse.ArgumentParser(description="Keratitis unified tester (Py39)")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--img', type=str, help='Path to single image to predict')
    group.add_argument('--folder', type=str, help='Path to dataset folder containing subfolders (keratitis, normal, other)')
    p.add_argument('--arch', type=str, default='densenet121', choices=['densenet121', 'resnet50', 'inception_v3'],
                   help='Model architecture')
    p.add_argument('--save-dir', type=str, default='test_results', help='Directory to write results')
    p.add_argument('--image-size', type=int, default=None, help='Override input image size (default: 224 or 299 for inception)')
    p.add_argument('--classes', type=str, default='keratitis,normal,other', help='Comma-separated class order (true->index)')
    p.add_argument('--no-heatmap', action='store_true', help='Do not save heatmap image')
    p.add_argument('--no-csv', action='store_true', help='Do not save CSV results')
    p.add_argument('--gpu', action='store_true', help='Force GPU if available')
    return p.parse_args()


# ----------------------
# Build / load model
# ----------------------
def build_model(arch, num_classes=3, pretrained=True, image_size=None):
    arch = arch.lower()
    if arch == 'densenet121':
        model = models.densenet121(pretrained=pretrained)
        model.classifier = nn.Linear(model.classifier.in_features, num_classes)
    elif arch == 'resnet50':
        model = models.resnet50(pretrained=pretrained)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
    elif arch == 'inception_v3':
        model = models.inception_v3(pretrained=pretrained, aux_logits=True)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, num_classes)
        model.aux_logits = False
    else:
        raise ValueError(f"Unsupported arch: {arch}")
    return model


def load_checkpoint_if_exists(model, arch):
    ckpt = f'./{arch}_model_best.pth.tar'
    if os.path.exists(ckpt):
        print(f"Loading checkpoint {ckpt}")
        ck = torch.load(ckpt, map_location='cpu')
        state = ck.get('state_dict', ck)
        try:
            model.load_state_dict(state)
        except RuntimeError:
            # Try swapping module. prefix
            new_state = {}
            for k, v in state.items():
                if k.startswith('module.'):
                    new_state[k.replace('module.', '')] = v
                else:
                    new_state['module.'+k] = v
            model.load_state_dict(new_state, strict=False)
        print("Checkpoint loaded (strict=False).")
    else:
        print(f"No checkpoint found at {ckpt}; using torchvision pretrained base (then custom final layer).")


# ----------------------
# Transforms
# ----------------------
def get_transforms(image_size=None, advprop=False):
    if image_size is None:
        image_size = 299 if args.arch == 'inception_v3' else 224
    if advprop:
        normalize = transforms.Lambda(lambda x: x * 2.0 - 1.0)
    else:
        normalize = transforms.Normalize(mean=[0.5765036, 0.34929818, 0.2401832],
                                         std=[0.2179051, 0.19200659, 0.17808074])
    val_tf = transforms.Compose([
        transforms.Resize((image_size, image_size), interpolation=Image.BICUBIC),
        transforms.ToTensor(),
        normalize,
    ])
    return val_tf


# ----------------------
# Utilities: save misclassified
# ----------------------
def save_misclassified(save_root, true_label, pred_label, src_path):
    # folder names: true_pred e.g. normal_keratitis
    tn = class_names[true_label]
    pn = class_names[pred_label]
    dest_dir = os.path.join(save_root, f"{tn}_{pn}")
    os.makedirs(dest_dir, exist_ok=True)
    shutil.copy(src_path, os.path.join(dest_dir, os.path.basename(src_path)))


# ----------------------
# Prediction helpers
# ----------------------
def predict_tensor(model, tensor, device):
    model.eval()
    with torch.no_grad():
        tensor = tensor.to(device)
        out = model(tensor)
        probs = F.softmax(out, dim=1).cpu().numpy()
    return probs[0]


def predict_image_file(model, val_tf, device, path):
    img = Image.open(path).convert('RGB')
    t = val_tf(img).unsqueeze(0)
    probs = predict_tensor(model, t, device)
    pred_idx = int(probs.argmax())
    return pred_idx, probs


# ----------------------
# Folder testing
# ----------------------
def test_folder(model, val_tf, device, folder_path, save_root, csv_writer=None):
    y_true = []
    y_pred = []
    rows = []

    for true_idx, cls in enumerate(class_names):
        cls_folder = os.path.join(folder_path, cls)
        if not os.path.isdir(cls_folder):
            print(f"Warning: missing folder {cls_folder} - skipping")
            continue
        for fname in sorted(os.listdir(cls_folder)):
            if not fname.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tif')):
                continue
            path = os.path.join(cls_folder, fname)
            pred_idx, probs = predict_image_file(model, val_tf, device, path)
            y_true.append(true_idx)
            y_pred.append(pred_idx)
            # save misclassified
            if pred_idx != true_idx:
                save_misclassified(save_root, true_idx, pred_idx, path)
            row = {
                'file': path,
                'true': class_names[true_idx],
                'pred': class_names[pred_idx],
                'p0': float(probs[0]), 'p1': float(probs[1]), 'p2': float(probs[2])
            }
            rows.append(row)
            if csv_writer:
                csv_writer.writerow(row.values())
    return y_true, y_pred, rows


# ----------------------
# Save confusion heatmap
# ----------------------
def plot_and_save_confusion(cm, labels, outpath):
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(cm, interpolation='nearest', aspect='auto')
    ax.figure.colorbar(im, ax=ax)
    # ticks and labels
    ax.set(xticks=np.arange(len(labels)), yticks=np.arange(len(labels)),
           xticklabels=labels, yticklabels=labels,
           ylabel='True label', xlabel='Predicted label',
           title='Confusion matrix')
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")
    # annotate
    thresh = np.max(cm) / 2.
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, format(cm[i, j], 'd'),
                    ha="center", va="center",
                    color="white" if cm[i, j] > thresh else "black")
    plt.tight_layout()
    fig.savefig(outpath)
    plt.close(fig)


# ----------------------
# Main
# ----------------------
if __name__ == '__main__':
    args = parse_args()

    # class order
    class_names = [c.strip() for c in args.classes.split(',')]
    if len(class_names) != 3:
        raise ValueError("Provide exactly 3 classes in --classes (order matters)")

    # device
    use_cuda = torch.cuda.is_available() and args.gpu
    device = torch.device('cuda' if use_cuda else 'cpu')
    print("Using device:", device)

    # build model and load checkpoint (if present)
    model = build_model(args.arch, num_classes=len(class_names), pretrained=True)
    load_checkpoint_if_exists(model, args.arch)
    model.to(device)

    # transforms
    val_tf = get_transforms(args.image_size)

    # prepare save dirs
    save_root = os.path.join(args.save_dir, args.arch)
    os.makedirs(save_root, exist_ok=True)
    # create misclassification folders
    for t in class_names:
        for p in class_names:
            if t == p: continue
            os.makedirs(os.path.join(save_root, f"{t}_{p}"), exist_ok=True)

    # CSV setup
    csv_path = os.path.join(save_root, f"{args.arch}_results.csv")
    csv_file = None
    csv_writer = None
    if not args.no_csv:
        csv_file = open(csv_path, 'w', newline='', encoding='utf-8')
        csv_writer = csv.writer(csv_file)
        csv_writer.writerow(['file', 'true', 'pred', 'p_'+class_names[0], 'p_'+class_names[1], 'p_'+class_names[2]])

    # Single image mode
    if args.img:
        if not os.path.exists(args.img):
            raise FileNotFoundError(f"Image not found: {args.img}")
        pred_idx, probs = predict_image_file(model, val_tf, device, args.img)
        prob_str = ', '.join([f"{class_names[i]}: {probs[i]*100:.2f}%" for i in range(len(class_names))])
        print(f"Prediction: {class_names[pred_idx]} ({prob_str})")
        # optionally save csv row (no true label)
        if not args.no_csv:
            csv_writer.writerow([args.img, '', class_names[pred_idx], probs[0], probs[1], probs[2]])
        if csv_file:
            csv_file.close()
        # finish
        print("Done.")

    # Folder mode
    else:
        folder = args.folder
        if not os.path.isdir(folder):
            raise FileNotFoundError(f"Folder missing: {folder}")

        print("Testing folder:", folder)
        y_true, y_pred, rows = test_folder(model, val_tf, device, folder, save_root, csv_writer)

        if csv_file:
            csv_file.close()

        if len(y_true) == 0:
            print("No files tested (check folder structure and file extensions).")
        else:
            cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))
            print("\nConfusion matrix (rows=true, cols=pred):")
            print(cm)

            # save confusion text
            cm_txt = os.path.join(save_root, f"{args.arch}_confusion.txt")
            with open(cm_txt, 'w') as f:
                for row in cm.tolist():
                    f.write(str(row) + '\n')

            # classification report
            rep = classification_report(y_true, y_pred, target_names=class_names, zero_division=0)
            print("\nClassification report:\n", rep)
            with open(os.path.join(save_root, f"{args.arch}_report.txt"), 'w') as f:
                f.write(rep)

            # heatmap
            if not args.no_heatmap:
                hm_path = os.path.join(save_root, f"{args.arch}_confusion.png")
                plot_and_save_confusion(np.array(cm), class_names, hm_path)
                print("Saved heatmap to", hm_path)

            print("CSV (if enabled) saved to", csv_path)
            print("Misclassified images saved under", save_root)

    print("All done.")
