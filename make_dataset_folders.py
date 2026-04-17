import os

BASE = "data"
subsets = ["train1", "val1"]
classes = ["keratitis", "normal", "other"]

for sub in subsets:
    for cls in classes:
        path = os.path.join(BASE, sub, cls)
        os.makedirs(path, exist_ok=True)
        print("Created:", path)

print("\nDataset folder structure is ready.")
