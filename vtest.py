import sys
import importlib

print("=== PYTHON VERSION CHECK ===")
print(sys.version)
print()

required_packages = {
    "torch": "1.10.0",
    "torchvision": "0.11.1",
    "numpy": "1.19.3",
    "scipy": "1.6.3",
    "skimage": "0.18.3",
    "cv2": "4.3.0.38",
    "joblib": "0.16.0",
    "matplotlib": "3.4.3",
    "sklearn": "0.24.2",
    "yaml": "6.0"
}

print("=== PACKAGE CHECK ===")
for pkg, version in required_packages.items():
    try:
        mod = importlib.import_module(pkg)
        print(f"[OK] {pkg} imported successfully")
    except Exception as e:
        print(f"[FAIL] Cannot import {pkg}: {e}")
print()

# ---- PyTorch detailed checks ----
print("=== PYTORCH CHECK ===")
try:
    import torch
    print("Torch version =", torch.__version__)
    print("CUDA available =", torch.cuda.is_available())
    
    if torch.cuda.is_available():
        print("CUDA device =", torch.cuda.get_device_name(0))
    else:
        print("Running in CPU mode (OK for testing)")
except Exception as e:
    print("[ERROR] PyTorch check failed:", e)
print()

# ---- ImageIO & skimage compatibility ----
print("=== IMAGE LIBRARY CHECK ===")
try:
    from imageio import imread
    print("[OK] imageio.imread available")
except:
    print("[FAIL] imageio.imread not working")

try:
    from skimage.transform import resize
    print("[OK] skimage.resize available")
except:
    print("[FAIL] skimage.resize not working")
print()

print("=== ENVIRONMENT READY ===")
print("If everything shows [OK], your Python 3.9 environment is ready for running the Keratitis project.")
