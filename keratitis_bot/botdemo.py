import os
import torch
import torch.nn.functional as F
import torchvision.transforms as transforms
import torchvision.models as models
from PIL import Image
import cv2
import numpy as np
import sqlite3
from datetime import datetime
import timm
import asyncio
import shutil

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    CallbackQueryHandler,
    ConversationHandler,
    filters
)

# -------------------------
# CONVERSATION STATES
# -------------------------
NAME, AGE, BLOOD, MEDICAL, HEALTH_ID = range(5)

# -------------------------
# CONFIG
# -------------------------
BOT_TOKEN = "8314692549:AAGyM1GvNXFmY37X3wJB9-GXkG9P0a_Esr0"
UPLOAD_DIR = "images/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

DB_PATH = "history.db"

MODEL_PATH = "densenet121_model_best.pth.tar"
CLASS_NAMES = ["keratitis", "normal", "other"]
device = torch.device("cpu")

FEEDBACK_BASE_DIR = "feedback_dataset"
FEEDBACK_TYPES = ["correct", "incorrect", "uncertain"]
CLASSES = CLASS_NAMES

for f in FEEDBACK_TYPES:
    for c in CLASSES:
        os.makedirs(os.path.join(FEEDBACK_BASE_DIR, f, c), exist_ok=True)

# -------------------------
# DATABASE
# -------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        health_id TEXT PRIMARY KEY,
        telegram_id INTEGER,
        name TEXT,
        age INTEGER,
        blood_group TEXT,
        medical_notes TEXT,
        created_at TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS history (
        health_id TEXT,
        timestamp TEXT,
        TEXT,
        confidence REAL,
        risk TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS feedback (
        health_id TEXT,
        timestamp TEXT,
        predicted_TEXT,
        confidence REAL,
        user_feedback TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

def get_user_by_telegram(tid):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT health_id, name FROM users WHERE telegram_id=?", (tid,))
    row = c.fetchone()
    conn.close()
    return row

def is_health_id_taken(hid):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT 1 FROM users WHERE health_id=?", (hid,))
    r = c.fetchone()
    conn.close()
    return r is not None

# -------------------------
# MODELS
# -------------------------
def load_densenet():
    m = models.densenet121(pretrained=False)
    m.classifier = torch.nn.Linear(m.classifier.in_features, 3)
    ckpt = torch.load("densenet121_checkpoint.pth.tar", map_location=device)
    m.load_state_dict(ckpt.get("state_dict", ckpt), strict=False)
    m.eval()
    return m.to(device)

def load_efficientnet():
    m = timm.create_model("efficientnet_b0", pretrained=False, num_classes=3)
    ckpt = torch.load("efficientnet_b0_model_best.pth.tar", map_location=device)
    m.load_state_dict(ckpt.get("state_dict", ckpt), strict=False)
    m.eval()
    return m.to(device)

model_dense = load_densenet()
model_eff = load_efficientnet()

# -------------------------
# GRAD-CAM HOOKS
# -------------------------
activations, gradients = None, None

def save_activation(m, i, o):
    global activations
    activations = o

def save_gradient(m, gi, go):
    global gradients
    gradients = go[0]

model_dense.features.denseblock4.register_forward_hook(save_activation)
model_dense.features.denseblock4.register_backward_hook(save_gradient)

# -------------------------
# TRANSFORM
# -------------------------
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.5765, 0.3493, 0.2402],
        std=[0.2179, 0.1920, 0.1781]
    )
])

# -------------------------
# INFERENCE
# -------------------------
def run_model(img_path):
    img = Image.open(img_path).convert("RGB")
    t = transform(img).unsqueeze(0)

    with torch.no_grad():
        p1 = F.softmax(model_dense(t), dim=1)
        p2 = F.softmax(model_eff(t), dim=1)
        probs = (p1 + p2) / 2
        conf, pred = torch.max(probs, 1)

    risk = "Low" if conf < 0.6 else "Medium" if conf < 0.85 else "High"
    return CLASS_NAMES[pred], conf.item(), risk, pred.item()

def save_history(hid, cond, conf, risk):
    if not hid:
        return
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO history VALUES (?, ?, ?, ?, ?)",
              (hid, datetime.now(), cond, conf, risk))
    conn.commit()
    conn.close()

def save_feedback(hid, cond, conf, fb):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO feedback VALUES (?, ?, ?, ?, ?)",
              (hid, datetime.now(), cond, conf, fb))
    conn.commit()
    conn.close()

# -------------------------
# GRAD-CAM
# -------------------------
def generate_gradcam(img_path, idx):
    img = cv2.imread(img_path)
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    t = transform(Image.fromarray(rgb)).unsqueeze(0)
    t.requires_grad = True

    model_dense.zero_grad()
    out = model_dense(t)
    out[0, idx].backward()

    w = torch.mean(gradients, dim=(0,2,3))
    for i in range(activations.shape[1]):
        activations[:, i] *= w[i]

    h = torch.mean(activations, dim=1).squeeze()
    h = np.maximum(h.detach().numpy(), 0)
    h /= h.max()

    h = cv2.resize(h, (img.shape[1], img.shape[0]))
    heat = cv2.applyColorMap(np.uint8(255*h), cv2.COLORMAP_JET)
    cam = cv2.addWeighted(rgb, 0.6, heat, 0.4, 0)

    out_path = img_path.replace(".jpg", "_gradcam.jpg")
    cv2.imwrite(out_path, cv2.cvtColor(cam, cv2.COLOR_RGB2BGR))
    return out_path

# -------------------------
# START / RESUME / SWITCH
# -------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tid = update.message.from_user.id
    user = get_user_by_telegram(tid)

    if user:
        hid, name = user
        context.user_data["health_id"] = hid

        kb = [[
            InlineKeyboardButton("✅ Continue", callback_data="continue_user"),
            InlineKeyboardButton("🔄 Switch User", callback_data="switch_user")
        ]]

        await update.message.reply_text(
            f"👋 Welcome back, {name}!\n\n"
            "Do you want to continue or switch user?",
            reply_markup=InlineKeyboardMarkup(kb)
        )
        return ConversationHandler.END

    kb = [[
        InlineKeyboardButton("🆕 New User", callback_data="new_user"),
        InlineKeyboardButton("🔑 I Have a Health ID", callback_data="existing_user")
    ]]

    await update.message.reply_text(
        "👁️ Welcome to the AI Eye Screening Bot\n\nChoose an option:",
        reply_markup=InlineKeyboardMarkup(kb)
    )
    return ConversationHandler.END

async def resume_or_switch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    if q.data == "continue_user":
        await q.edit_message_text(
            "✅ Session resumed.\n\nSend an eye image for screening."
        )

    elif q.data == "switch_user":
        context.user_data.clear()
        kb = [[
            InlineKeyboardButton("🆕 New User", callback_data="new_user"),
            InlineKeyboardButton("🔑 I Have a Health ID", callback_data="existing_user")
        ]]
        await q.edit_message_text(
            "🔄 User switch initiated.\n\nChoose an option:",
            reply_markup=InlineKeyboardMarkup(kb)
        )

# -------------------------
# IMAGE HANDLER
# -------------------------
async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)

    path = os.path.join(UPLOAD_DIR, f"{photo.file_id}.jpg")
    await file.download_to_drive(path)

    label, conf, risk, idx = run_model(path)
    save_history(context.user_data.get("health_id"), label, conf, risk)

    cam = generate_gradcam(path, idx)

    await update.message.reply_text(
        f"🩺 *Result*\n\n"
        f"Condition: *{label.upper()}*\n"
        f"Confidence: *{conf*100:.2f}%*\n"
        f"Risk: *{risk}*\n\n"
        "_Preliminary screening only_",
        parse_mode="Markdown"
    )

    await update.message.reply_photo(
        photo=open(cam, "rb"),
        caption="🔍 Grad-CAM Explanation",
        parse_mode="Markdown"
    )

# -------------------------
# MAIN
# -------------------------
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(resume_or_switch,
                    pattern="^(continue_user|switch_user)$"))
    app.add_handler(MessageHandler(filters.PHOTO, handle_image))

    print("🤖 Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
