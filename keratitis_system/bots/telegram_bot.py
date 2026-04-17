# -------------------------
# IMPORTS
# -------------------------
import os
import asyncio

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

from config.settings import BOT_TOKEN
from database.db import (
    init_db,
    get_user_by_telegram,
    is_health_id_taken,
    save_history,
    save_feedback,
    clear_history
)

from services.screening_service import run_screening
from feedback.feedback_service import copy_image_to_feedback_dataset

# -------------------------
# CONSTANTS
# -------------------------
UPLOAD_DIR = "images/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# -------------------------
# CONVERSATION STATES
# -------------------------
NAME, AGE, BLOOD, MEDICAL, HEALTH_ID = range(5)

# =====================================================
# HANDLER FUNCTIONS (SAME BEHAVIOR AS OLD bot.py)
# =====================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.message.from_user.id
    existing = get_user_by_telegram(telegram_id)

    if existing:
        health_id, name = existing
        keyboard = [[
            InlineKeyboardButton("✅ Continue", callback_data="continue_user"),
            InlineKeyboardButton("🔄 Switch User", callback_data="switch_user")
        ]]
        await update.message.reply_text(
            f"👋 Welcome back, {name}!\n\nWould you like to continue or switch?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data["health_id"] = health_id
        return ConversationHandler.END

    keyboard = [[
        InlineKeyboardButton("🆕 New User", callback_data="new_user"),
        InlineKeyboardButton("🔑 I Have a Health ID", callback_data="existing_user")
    ]]
    await update.message.reply_text(
        "👁️ *Welcome to the AI Eye Screening Bot*\n\nPlease choose an option:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

    return ConversationHandler.END


async def start_choice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "new_user":
        await query.edit_message_text("🆕 What is your name?")
        return NAME

    if query.data == "existing_user":
        await query.edit_message_text("🔑 Enter your Health ID:")
        return HEALTH_ID


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["name"] = update.message.text
    await update.message.reply_text("📅 What is your age?")
    return AGE


async def get_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["age"] = update.message.text
    await update.message.reply_text("🩸 Blood group?")
    return BLOOD


async def get_blood(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["blood"] = update.message.text
    await update.message.reply_text("📝 Medical notes?")
    return MEDICAL


async def get_medical(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["medical"] = update.message.text
    await update.message.reply_text("🆔 Enter Health ID:")
    return HEALTH_ID


async def get_health_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    health_id = update.message.text.strip()

    if is_health_id_taken(health_id):
        await update.message.reply_text("❌ Health ID already exists.")
        return HEALTH_ID

    context.user_data["health_id"] = health_id
    await update.message.reply_text("✅ Registration complete!")
    return ConversationHandler.END


# -------------------------
# IMAGE HANDLER (FULL ML FLOW)
# -------------------------
async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)

    user_id = update.message.from_user.id
    image_path = os.path.join(UPLOAD_DIR, f"{user_id}_{photo.file_id}.jpg")
    await file.download_to_drive(image_path)

    await update.message.reply_text("🧠 Analyzing image, please wait...")

    result = run_screening(image_path)

    if result["status"] != "success":
        await update.message.reply_text(result["message"], parse_mode="Markdown")
        return

    health_id = context.user_data.get("health_id")
    save_history(
        health_id,
        result["condition"],
        result["confidence"],
        result["risk"]
    )

    await update.message.reply_text(result["text"], parse_mode="Markdown")

    await update.message.reply_photo(
        photo=open(result["gradcam"], "rb"),
        caption=result["gradcam_text"],
        parse_mode="Markdown"
    )

    keyboard = [[
        InlineKeyboardButton("✅ Correct", callback_data="feedback_correct"),
        InlineKeyboardButton("❌ Incorrect", callback_data="feedback_incorrect"),
        InlineKeyboardButton("🤔 Not Sure", callback_data="feedback_unsure")
    ]]

    context.user_data["last_prediction"] = result
    context.user_data["last_image"] = image_path

    await asyncio.sleep(1)
    await update.effective_chat.send_message(
        "🗣️ Was this prediction correct?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# -------------------------
# FEEDBACK HANDLER
# -------------------------
async def feedback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    feedback_map = {
        "feedback_correct": "correct",
        "feedback_incorrect": "incorrect",
        "feedback_unsure": "uncertain"
    }

    feedback = feedback_map.get(query.data)
    data = context.user_data.get("last_prediction")
    image_path = context.user_data.get("last_image")

    save_feedback(
        data["health_id"],
        data["condition"],
        data["confidence"],
        feedback
    )

    copy_image_to_feedback_dataset(
        image_path,
        feedback,
        data["condition"]
    )

    await query.edit_message_text(
        "🙏 Thank you for your feedback!"
    )


# -------------------------
# COMMANDS
# -------------------------
async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📊 History available")


async def clear_history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clear_history(context.user_data.get("health_id"))
    await update.message.reply_text("🧹 History cleared")


async def switch_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("health_id", None)
    await update.message.reply_text("🔄 User switched")


# =====================================================
# CONVERSATION HANDLER
# =====================================================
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

# =====================================================
# BOT ENTRY POINT
# =====================================================
def start_bot():
    init_db()
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(feedback_handler, pattern="^feedback_"))
    app.add_handler(CommandHandler("history", history_command))
    app.add_handler(CommandHandler("clear_history", clear_history_command))
    app.add_handler(CommandHandler("switch_user", switch_user_command))
    app.add_handler(MessageHandler(filters.PHOTO, handle_image))

    print("🤖 Telegram Bot is running...")
    app.run_polling()
