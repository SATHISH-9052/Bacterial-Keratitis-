from torchvision import transforms

# -------------------------
# IMAGE TRANSFORM
# -------------------------
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.5765036, 0.34929818, 0.2401832],
        std=[0.2179051, 0.19200659, 0.17808074]
    )
])
