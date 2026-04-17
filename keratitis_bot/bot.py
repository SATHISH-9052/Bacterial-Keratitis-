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

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler

import asyncio

import os
import torch
import timm
from torchvision import models

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))



from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
    ConversationHandler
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

# -------------------------
# DATABASE (SQLite)
# -------------------------
DB_PATH = "history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Users table (Health ID + profile)
    cursor.execute("""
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

    # History table linked to Health ID
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS history (
            health_id TEXT,
            timestamp TEXT,
            condition TEXT,
            confidence REAL,
            risk TEXT
        )
    """)

    # Feedback table (Human-in-the-loop)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS feedback (
        health_id TEXT,
        timestamp TEXT,
        predicted_condition TEXT,
        confidence REAL,
        user_feedback TEXT
    )
""")


    conn.commit()
    conn.close()


init_db()

def get_user_by_telegram(telegram_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT health_id, name FROM users WHERE telegram_id=?",
        (telegram_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row

def is_health_id_taken(health_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT 1 FROM users WHERE health_id=?",
        (health_id,)
    )
    exists = cursor.fetchone() is not None
    conn.close()
    return exists


# -------------------------
# MODEL CONFIG
# -------------------------
MODEL_PATH = "densenet121_model_best.pth.tar"
CLASS_NAMES = ["Bacterial keratitis", "normal", "other"]
device = torch.device("cpu")

# -------------------------
# FEEDBACK DATASET DIRS
# -------------------------
FEEDBACK_BASE_DIR = "feedback_dataset"
FEEDBACK_TYPES = ["correct", "incorrect", "uncertain"]
CLASSES = ["Bacterial keratitis", "normal", "others"]

for ftype in FEEDBACK_TYPES:
    for cls in CLASSES:
        os.makedirs(
            os.path.join(FEEDBACK_BASE_DIR, ftype, cls),
            exist_ok=True
        )

# -------------------------
# EYE VALIDATOR MODEL
# -------------------------
EYE_CLASSES = ["eye", "non_eye"]
EYE_CONF_THRESHOLD = 0.75  # conservative

def load_eye_validator():
    model = models.mobilenet_v2(pretrained=False)
    model.classifier[1] = torch.nn.Linear(
        model.classifier[1].in_features, 2
    )

    # ✅ FIX: absolute path relative to this file
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    MODEL_PATH = os.path.join(BASE_DIR, "eye_validator_model.pth")

    state_dict = torch.load(
        MODEL_PATH,
        map_location=device
    )

    model.load_state_dict(state_dict, strict=False)
    model.eval()
    return model.to(device)

eye_validator = load_eye_validator()


# -------------------------
# LOAD MODEL
# -------------------------
def load_model():
    model = models.densenet121(pretrained=False)
    num_ftrs = model.classifier.in_features
    model.classifier = torch.nn.Linear(num_ftrs, 3)

    MODEL_PATH = os.path.join(BASE_DIR, "densenet121_model_best.pth.tar")

    checkpoint = torch.load(MODEL_PATH, map_location=device)
    state_dict = checkpoint.get("state_dict", checkpoint)
    model.load_state_dict(state_dict, strict=False)

    model.eval()
    return model.to(device)

model = load_model()


def load_densenet():
    model = models.densenet121(pretrained=False)
    model.classifier = torch.nn.Linear(
        model.classifier.in_features, 3
    )

    MODEL_PATH = os.path.join(BASE_DIR, "densenet121_checkpoint.pth.tar")

    checkpoint = torch.load(MODEL_PATH, map_location=device)
    state_dict = checkpoint.get("state_dict", checkpoint)
    model.load_state_dict(state_dict, strict=False)

    model.eval()
    return model.to(device)


def load_efficientnet():
    model = timm.create_model(
        "efficientnet_b0",
        pretrained=False,
        num_classes=3
    )

    MODEL_PATH = os.path.join(BASE_DIR, "efficientnet_b0_model_best.pth.tar")

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=device
    )
    state_dict = checkpoint.get("state_dict", checkpoint)
    model.load_state_dict(state_dict, strict=False)

    model.eval()
    return model.to(device)

model_dense = load_densenet()
model_eff = load_efficientnet()



# -------------------------
# GRAD-CAM HOOKS
# -------------------------
activations = None
gradients = None

def save_activation(module, input, output):
    global activations
    activations = output

def save_gradient(module, grad_input, grad_output):
    global gradients
    gradients = grad_output[0]

target_layer = model_dense.features.denseblock4
target_layer.register_forward_hook(save_activation)
target_layer.register_backward_hook(save_gradient)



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

def validate_eye_image(image_path):
    image = Image.open(image_path).convert("RGB")
    tensor = transform(image).unsqueeze(0).to(device)

    with torch.no_grad():
        probs = F.softmax(eye_validator(tensor), dim=1)
        conf, pred = torch.max(probs, dim=1)

    label = EYE_CLASSES[pred.item()]
    confidence = conf.item()

    if label != "eye" or confidence < EYE_CONF_THRESHOLD:
        return False, confidence

    return True, confidence



# -------------------------
# MODEL INFERENCE
# -------------------------
def run_model(image_path):
    image = Image.open(image_path).convert("RGB")
    tensor = transform(image).unsqueeze(0).to(device)

    with torch.no_grad():
        probs_dense = F.softmax(model_dense(tensor), dim=1)
        probs_eff = F.softmax(model_eff(tensor), dim=1)

        # Ensemble: average probabilities
        probs = (probs_dense + probs_eff) / 2
        confidence, pred = torch.max(probs, dim=1)

    label = CLASS_NAMES[pred.item()]
    conf = confidence.item()

    if conf < 0.60:
        risk = "Low"
    elif conf < 0.85:
        risk = "Medium"
    else:
        risk = "High"

    return label, conf, risk, pred.item()

def save_history(health_id, condition, confidence, risk):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO history VALUES (?, ?, ?, ?, ?)",
        (
            health_id,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            condition,
            confidence,
            risk
        )
    )
    conn.commit()
    conn.close()


def save_feedback(health_id, condition, confidence, feedback):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO feedback VALUES (?, ?, ?, ?, ?)",
        (
            health_id,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            condition,
            confidence,
            feedback
        )
    )
    conn.commit()
    conn.close()



def clear_history(health_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM history WHERE health_id=?",
        (health_id,)
    )
    conn.commit()
    conn.close()



# -------------------------
# GRAD-CAM GENERATION
# -------------------------
def generate_gradcam(image_path, class_idx):
    image = cv2.imread(image_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    img_resized = cv2.resize(image, (224, 224))

    img_tensor = transform(Image.fromarray(img_resized)).unsqueeze(0).to(device)
    img_tensor.requires_grad = True

    model_dense.zero_grad()
    output = model_dense(img_tensor)
    score = output[0, class_idx]
    score.backward()

    pooled_grads = torch.mean(gradients, dim=[0, 2, 3])

    for i in range(activations.shape[1]):
        activations[:, i, :, :] *= pooled_grads[i]

    heatmap = torch.mean(activations, dim=1).squeeze()
    heatmap = np.maximum(heatmap.detach().cpu().numpy(), 0)
    heatmap /= heatmap.max()

    heatmap = cv2.resize(heatmap, (image.shape[1], image.shape[0]))
    heatmap = np.uint8(255 * heatmap)
    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

    superimposed_img = cv2.addWeighted(image, 0.6, heatmap, 0.4, 0)

    cam_path = image_path.replace(".jpg", "_gradcam.jpg")
    cv2.imwrite(cam_path, cv2.cvtColor(superimposed_img, cv2.COLOR_RGB2BGR))

    return cam_path

import shutil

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


# -------------------------
# COMMAND HANDLERS
# -------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.message.from_user.id
    existing = get_user_by_telegram(telegram_id)

    # ---------- EXISTING USER ----------
    if existing:
        health_id, name = existing

        keyboard = [
            [
                InlineKeyboardButton("✅ Continue", callback_data="continue_user"),
                InlineKeyboardButton("🔄 Switch User", callback_data="switch_user")
            ]
        ]

        await update.message.reply_text(
            f"👋 Welcome back, {name}!\n\n"
            "Would you like to continue with this user or switch?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        # store temporarily
        context.user_data["health_id"] = health_id
        return ConversationHandler.END

    # ---------- NEW USER ----------
    keyboard = [
        [
            InlineKeyboardButton("🆕 New User", callback_data="new_user"),
            InlineKeyboardButton("🔑 I Have a Health ID", callback_data="existing_user")
        ]
    ]

    await update.message.reply_text(
        "👁️ *Welcome to the AI Eye Screening Bot*\n\n"
        "Please choose an option to continue:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

    return ConversationHandler.END

async def resume_or_switch_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "continue_user":
        await query.edit_message_text(
            "✅ Session resumed.\n\n"
            "You can now send an eye image for screening."
        )
        return ConversationHandler.END

    elif query.data == "switch_user":
        context.user_data.pop("health_id", None)

        keyboard = [
            [
                InlineKeyboardButton("🆕 New User", callback_data="new_user"),
                InlineKeyboardButton("🔑 I Have a Health ID", callback_data="existing_user")
            ]
        ]

        await query.edit_message_text(
            "🔄 User switch initiated.\n\n"
            "Please choose an option:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return ConversationHandler.END



async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["name"] = update.message.text
    await update.message.reply_text("📅 What is your age?")
    return AGE

async def get_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.text.isdigit():
        await update.message.reply_text("❗ Please enter a valid age.")
        return AGE
    context.user_data["age"] = int(update.message.text)
    await update.message.reply_text("🩸 What is your blood group? (e.g., O+, A-)")
    return BLOOD

async def get_blood(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["blood"] = update.message.text.upper()
    await update.message.reply_text(
        "📝 Any relevant medical info? (e.g., diabetes, contact lens use)\n"
        "Type 'none' if not applicable."
    )
    return MEDICAL

async def get_medical(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["medical"] = update.message.text
    await update.message.reply_text(
        "🔐 Create a unique Health ID for yourself.\n"
        "This ID can be used to access your history from any device.\n\n"
        "👉 Enter your Health ID:"
    )
    return HEALTH_ID

async def get_health_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    health_id = update.message.text.strip()

    # -------- GUEST MODE --------
    if health_id.lower() in ["skip", "guest"]:
        context.user_data["health_id"] = None

        await update.message.reply_text(
            "👤 You are continuing as a *guest user*.\n\n"
            "You can send an eye image for screening.\n"
            "⚠️ History and feedback will not be saved.",
            parse_mode="Markdown"
        )
        return ConversationHandler.END

    # -------- EXISTING USER CHECK --------
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name, telegram_id FROM users WHERE health_id=?",
        (health_id,)
    )
    row = cursor.fetchone()

    if row:
        name, stored_tid = row

        # Check if this is a hospital pre-registered account (no telegram_id yet)
        if stored_tid is None or stored_tid == 0:
            cursor.execute(
                "UPDATE users SET telegram_id=? WHERE health_id=?",
                (update.message.from_user.id, health_id)
            )
            conn.commit()
            conn.close()

            context.user_data["health_id"] = health_id

            await update.message.reply_text(
                f"🏥 *Hospital Pre-Registration Detected!*\n\n"
                f"Welcome, *{name}*! Your account was pre-registered by your hospital.\n"
                f"Your Health ID: `{health_id}`\n\n"
                "✅ Your Telegram account is now linked.\n"
                "You can now send an eye image for screening.",
                parse_mode="Markdown"
            )
            return ConversationHandler.END

        # Prevent accidental hijacking
        if stored_tid and stored_tid != update.message.from_user.id:
            await update.message.reply_text(
                "⚠️ This Health ID is currently active on another account.\n"
                "If this is you, please use /switch_user on that device."
            )
            conn.close()
            return ConversationHandler.END

        cursor.execute(
            "UPDATE users SET telegram_id=? WHERE health_id=?",
            (update.message.from_user.id, health_id)
        )
        conn.commit()
        conn.close()

        context.user_data["health_id"] = health_id

        await update.message.reply_text(
            f"👋 Welcome back, {name}!\n\n"
            "You can now send an eye image for screening."
        )
        return ConversationHandler.END

    # -------- NEW USER REGISTRATION CONTINUES --------
    conn.close()

    if is_health_id_taken(health_id):
        await update.message.reply_text(
            "❌ This Health ID is already taken.\n"
            "Please choose another one."
        )
        return HEALTH_ID

    # Continue new-user registration
    telegram_id = update.message.from_user.id

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            health_id,
            telegram_id,
            context.user_data["name"],
            context.user_data["age"],
            context.user_data["blood"],
            context.user_data["medical"],
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    conn.commit()
    conn.close()

    context.user_data["health_id"] = health_id

    await update.message.reply_text(
        "✅ Registration complete!\n\n"
        f"🆔 Your Health ID: *{health_id}*\n"
        "⚠️ Please keep it private.\n\n"
        "You can now send an eye image for screening.",
        parse_mode="Markdown"
    )

    return ConversationHandler.END



async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    health_id = context.user_data.get("health_id")

    if not health_id:
        await update.message.reply_text(
            "⚠️ You are currently in guest mode.\n"
            "History is available only for registered users."
        )
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT timestamp, condition, confidence, risk FROM history "
        "WHERE health_id=? ORDER BY timestamp DESC LIMIT 5",
        (health_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        await update.message.reply_text("📭 No history found.")
        return

    message = "📊 *Your Recent Eye Screening History*\n\n"
    for ts, cond, conf, risk in rows:
        message += (
            f"🗓 {ts}\n"
            f"Condition: {cond.upper()}\n"
            f"Confidence: {conf*100:.2f}%\n"
            f"Risk: {risk}\n\n"
        )

    await update.message.reply_text(message, parse_mode="Markdown")


async def clear_history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    health_id = context.user_data.get("health_id")

    if not health_id:
        await update.message.reply_text("⚠️ No user session found.")
        return

    clear_history(health_id)

    await update.message.reply_text(
        "🧹 *History Cleared Successfully*\n\n"
        "All your previous eye screening records have been removed.",
        parse_mode="Markdown"
    )


async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)

    user_id = update.message.from_user.id
    image_path = os.path.join(UPLOAD_DIR, f"{user_id}_{photo.file_id}.jpg")
    await file.download_to_drive(image_path)

    await update.message.reply_text("🧠 Analyzing image, please wait...")

    # -------------------------
    # STAGE 0: Eye validation
    # -------------------------
    is_eye, eye_conf = validate_eye_image(image_path)

    if not is_eye:
        await update.message.reply_text(
            "❌ *Image Not Suitable for Screening*\n\n"
            "The uploaded image does not appear to be a clear "
            "human eye photograph.\n\n"
            "Please upload a clear, close-up eye image "
            "with good lighting.",
            parse_mode="Markdown"
        )
        return

    # -------------------------
    # STAGE 1: Disease prediction
    # -------------------------
    label, conf, risk, class_idx = run_model(image_path)

    if conf < 0.50:
        await update.message.reply_text(
            "⚠️ *Low Confidence Result*\n\n"
            "The AI could not confidently analyze this eye image.\n"
            "Please try uploading a clearer image.",
            parse_mode="Markdown"
        )
        return

    health_id = context.user_data.get("health_id")
    save_history(health_id, label, conf, risk)

    response = (
        f"🩺 * Analysis Result*\n\n"
        f"Condition: *{label.upper()}*\n"
        f"Confidence: *{conf*100:.2f}%*\n"
        f"Risk Level: *{risk}*\n\n"
    )

    # Conditional Grad-CAM: skip for normal eyes with high confidence
    if label == "normal" and conf >= 0.85:
        response += (
            "✅ Your eye appears *normal* with high confidence.\n"
            "No further analysis or Grad-CAM visualization is needed.\n\n"
            "If you experience any symptoms, please consult an ophthalmologist."
        )
        await update.message.reply_text(response, parse_mode="Markdown")
    else:
        response += (
            "⚠️ This is a preliminary AI-based screening.\n"
            "Please consult an ophthalmologist for confirmation."
        )
        await update.message.reply_text(response, parse_mode="Markdown")

        cam_path = generate_gradcam(image_path, class_idx)
        await update.message.reply_photo(
            photo=open(cam_path, "rb"),
            caption=(
                "🔍 *Grad-CAM Explanation*\n\n"
                "🔴 *Red/Yellow*: Regions the AI focused on most\n"
                "🟢 *Green*: Moderate influence\n"
                "🔵 *Blue*: Minimal influence\n\n"
                "⚠️ This shows AI attention, not confirmed infection areas."
            ),
            parse_mode="Markdown"
        )

    # -------------------------
    # FEEDBACK BUTTONS
    # -------------------------
    keyboard = [
        [
            InlineKeyboardButton("✅ Correct", callback_data="feedback_correct"),
            InlineKeyboardButton("❌ Incorrect", callback_data="feedback_incorrect"),
            InlineKeyboardButton("🤔 Not Sure", callback_data="feedback_unsure")
        ]
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    context.user_data["last_prediction"] = {
        "health_id": health_id,
        "condition": label,
        "confidence": conf
    }
    context.user_data["last_image_path"] = image_path

    await asyncio.sleep(1)

    await update.effective_chat.send_message(
        "🗣️ Was this prediction correct?",
        reply_markup=reply_markup
    )


# -------------------------
# FEEDBACK CALLBACK HANDLER
# -------------------------
async def feedback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    feedback_map = {
        "feedback_correct": "correct",
        "feedback_incorrect": "incorrect",
        "feedback_unsure": "uncertain"
    }

    feedback = feedback_map.get(query.data, "uncertain")

    data = context.user_data.get("last_prediction")
    image_path = context.user_data.get("last_image_path")

    if not data or not image_path:
        await query.edit_message_text(
            "⚠️ Unable to process feedback."
        )
        return

    # Save feedback to DB
    save_feedback(
        data["health_id"],
        data["condition"],
        data["confidence"],
        feedback
    )

    # Copy image into curated dataset
    copy_image_to_feedback_dataset(
        image_path=image_path,
        feedback=feedback,
        predicted_class=data["condition"]
    )
    
    print("FEEDBACK:", feedback)
    print("IMAGE:", image_path)
    print("CLASS:", data["condition"])

    await query.edit_message_text(
        "🙏 Thank you for your feedback!\n"
        "Your response has been recorded and will help improve the system."
    )

async def start_choice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "new_user":
        await query.edit_message_text(
            "🆕 Let's get started.\n\n👉 What is your name?"
        )
        return NAME

    elif query.data == "existing_user":
        await query.edit_message_text(
            "🔑 Please enter your Health ID (or type guest):"
        )
        return HEALTH_ID


async def switch_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Clear current session user
    context.user_data.pop("health_id", None)

    await update.message.reply_text(
        "🔄 User switch initiated.\n\n"
        "Please enter your Health ID to continue.\n"
        "Or type *guest* to continue without an ID.",
        parse_mode="Markdown"
    )

    return HEALTH_ID

conv_handler = ConversationHandler(
    entry_points=[
        CommandHandler("start", start),
        CallbackQueryHandler(start_choice_handler, pattern="^(new_user|existing_user)$")
    ],
    states={
        NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
        AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_age)],
        BLOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_blood)],
        MEDICAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_medical)],
        HEALTH_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_health_id)],
    },
    fallbacks=[]
)

async def link_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Link an existing Telegram bot account to a hospital Health ID."""
    args = context.args
    telegram_id = update.message.from_user.id

    if not args:
        await update.message.reply_text(
            "🔗 *Link to Hospital Account*\n\n"
            "Usage: `/link YOUR_HEALTH_ID`\n\n"
            "Example: `/link HID-A3F2-9K7B`\n\n"
            "Your Health ID is provided by the hospital during registration.",
            parse_mode="Markdown"
        )
        return

    health_id = args[0].strip()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check if this health_id exists in the bot DB
    cursor.execute("SELECT name, telegram_id FROM users WHERE health_id=?", (health_id,))
    row = cursor.fetchone()

    if row:
        name, stored_tid = row
        # Pre-registered by hospital (no telegram_id yet)
        if stored_tid is None or stored_tid == 0:
            cursor.execute("UPDATE users SET telegram_id=? WHERE health_id=?", (telegram_id, health_id))
            conn.commit()
            conn.close()
            context.user_data["health_id"] = health_id
            await update.message.reply_text(
                f"✅ *Account Linked Successfully!*\n\n"
                f"Welcome, *{name}*!\n"
                f"Health ID: `{health_id}`\n\n"
                "Your hospital account is now connected.\n"
                "You can send an eye image for screening.",
                parse_mode="Markdown"
            )
        elif stored_tid == telegram_id:
            conn.close()
            context.user_data["health_id"] = health_id
            await update.message.reply_text(
                f"ℹ️ You are already linked to Health ID `{health_id}`.\n"
                "Send an eye image to start screening.",
                parse_mode="Markdown"
            )
        else:
            conn.close()
            await update.message.reply_text(
                "⚠️ This Health ID is linked to a different Telegram account.\n"
                "Please contact your hospital for assistance."
            )
    else:
        conn.close()
        await update.message.reply_text(
            f"❌ Health ID `{health_id}` not found.\n\n"
            "Please check the ID and try again, or contact your hospital.",
            parse_mode="Markdown"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 *How to use the Bacterial Keratitis AI Screening Bot:*\n\n"
        "1️⃣ Send a clear eye image\n"
        "2️⃣ Wait for AI analysis\n"
        "3️⃣ Receive result with confidence and explanation\n\n"
        "*Commands:*\n"
        "/start – Start or continue\n"
        "/history – View past screenings\n"
        "/clear_history – Delete screening history\n"
        "/switch_user – Switch Health ID / Guest\n"
        "/link – Link hospital Health ID\n"
        "/help – Show this help message",
        parse_mode="Markdown"
    )

# -------------------------
# MAIN
# -------------------------
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # Conversation handler FIRST
    app.add_handler(conv_handler)
    
    app.add_handler(
        CallbackQueryHandler(
        resume_or_switch_handler,
        pattern="^(continue_user|switch_user)$"
       )
    )

    
    # Feedback buttons
    app.add_handler(
        CallbackQueryHandler(
            feedback_handler,
            pattern="^feedback_"
        )
    )

    # Commands
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("history", history_command))
    app.add_handler(CommandHandler("clear_history", clear_history_command))
    app.add_handler(CommandHandler("switch_user", switch_user_command))
    app.add_handler(CommandHandler("link", link_command))

    # Image handler LAST
    app.add_handler(MessageHandler(filters.PHOTO, handle_image))

    print("🤖 Bot is running...")
    app.run_polling()
if __name__ == "__main__":
    main()
