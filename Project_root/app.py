import asyncio, shutil, os, sys
import nest_asyncio
from flask import Flask
from pyngrok import ngrok, conf
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from config.settings import (
    TELEGRAM_TOKEN,
    NGROK_TOKEN,
    SERVER_HOST,
    SERVER_PORT,
    WEBHOOK_PATH,
)
from bot.handlers.base_handlers import (
    start_handler,
    help_handler,
    login_handler,
    logout_handler,
    notify_handler,
    mute_handler,
    print_handler,
    echo_handler,
)
from bot.handlers.calculator_handlers import calc_handler
from bot.routes.webhook_routes import webhook, init_routes
from user import init_mqtt

nest_asyncio.apply()


def find_global_ngrok():
    """Use the global ngrok.exe, ignoring the pyngrok wrapper in the venv to avoid Windows Firewall issues."""
    venv_scripts_folder = os.path.normcase(os.path.normpath(os.path.dirname(sys.executable)))
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if os.path.normcase(os.path.normpath(folder)) == venv_scripts_folder:
            continue
        candidate = shutil.which("ngrok", path=folder)
        if candidate:
            return candidate
    return None


ngrok_exe = find_global_ngrok()
if not ngrok_exe:
    raise SystemExit(
        "A global installation for ngrok was not found. Install ngrok and ensure it is in your system PATH."
    )
print(f"Using ngrok: {ngrok_exe}")
conf.get_default().ngrok_path = ngrok_exe


def create_app():
    app = Flask(__name__)
    app.register_blueprint(webhook)
    return app


def main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    application = Application.builder().token(TELEGRAM_TOKEN).build()
    setup_handlers(application)
    loop.run_until_complete(application.initialize())
    loop.run_until_complete(application.start())

    try:
        ngrok.set_auth_token(NGROK_TOKEN)
    except Exception:
        pass
    public_url = ngrok.connect(SERVER_PORT).public_url
    webhook_url = f"{public_url}{WEBHOOK_PATH}"
    print(f"Webhook URL: {webhook_url}")
    loop.run_until_complete(application.bot.set_webhook(webhook_url))

    app = create_app()
    init_routes(application, loop)
    init_mqtt(application, loop)

    try:
        app.run(host=SERVER_HOST, port=SERVER_PORT, threaded=False, use_reloader=False)
    finally:
        loop.run_until_complete(application.stop())
        loop.close()


def setup_handlers(application):
    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(CommandHandler("help", help_handler))
    application.add_handler(CommandHandler("login", login_handler))
    application.add_handler(CommandHandler("logout", logout_handler))
    application.add_handler(CommandHandler("notify", notify_handler))
    application.add_handler(CommandHandler("mute", mute_handler))
    application.add_handler(CommandHandler("print", print_handler))
    application.add_handler(CommandHandler("calc", calc_handler))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, echo_handler)
    )


if __name__ == "__main__":
    main()