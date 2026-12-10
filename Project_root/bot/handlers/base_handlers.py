from telegram import Update
from telegram.ext import ContextTypes
from user import User, user_data


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /start command"""
    await update.message.reply_text("Hello! Usa /login <username> <password> per accedere.")


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /help command"""
    chat_id = update.effective_chat.id
    if chat_id in user_data and user_data[chat_id].logged:
        help_text = (
            "Here are the available commands:\n"
            "/start - Start the bot\n"
            "/logout - Log out\n"
            "/notify - Turn the Notification ON\n"
            "/mute - Turn the Notification OFF\n"
            "/print <ARM|DISARM> - Invia comando alla serra\n"
            "/help - Show this help message"
        )
    else:
        help_text = (
            "Here are the available commands:\n"
            "/start - Start the bot\n"
            "/login <username> <password> - Log in with your username and password\n"
            "/help - Show this help message"
        )
    await update.message.reply_text(help_text)


async def login_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /login command"""
    chat_id = update.effective_chat.id
    command = update.message.text.split()
    if len(command) != 3:
        await update.message.reply_text("Please provide a username and password.")
        return

    username = command[1]
    password = command[2]

    user = User(username, password)
    if user.login(username=username, password=password, chat_id=chat_id):
        user_data[chat_id] = user
        await update.message.reply_text("Logged Successfully")
    else:
        await update.message.reply_text("Wrong Credentials")


async def logout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /logout command"""
    chat_id = update.effective_chat.id
    if chat_id in user_data and user_data[chat_id].logged:
        user_data[chat_id].logout()
        await update.message.reply_text("Bye")
    else:
        await update.message.reply_text("You're not logged")


async def notify_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /notify command"""
    chat_id = update.effective_chat.id
    if chat_id in user_data and user_data[chat_id].logged:
        user_data[chat_id].notify()
        await update.message.reply_text("Notification ON")
    else:
        await update.message.reply_text("You're not logged")


async def mute_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /mute command"""
    chat_id = update.effective_chat.id
    if chat_id in user_data and user_data[chat_id].logged:
        user_data[chat_id].mute()
        await update.message.reply_text("Notification OFF")
    else:
        await update.message.reply_text("You're not logged")


async def print_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /print command (invia ARM/DISARM via MQTT)"""
    chat_id = update.effective_chat.id
    command = update.message.text.split()
    if len(command) >= 2 and chat_id in user_data and user_data[chat_id].logged:
        msg = " ".join(command[1:])
        user_data[chat_id].publish_command(msg)
        await update.message.reply_text(f"Sent: {msg}")
    elif chat_id not in user_data or not user_data[chat_id].logged:
        await update.message.reply_text("You're not logged")
    else:
        await update.message.reply_text("Usage: /print ARM or /print DISARM")


async def echo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Echo handler that replies with the same message received"""
    await update.message.reply_text(update.message.text)