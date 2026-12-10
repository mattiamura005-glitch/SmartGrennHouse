import os
import json
import asyncio
import urllib.request
import urllib.error
import paho.mqtt.client as mqtt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_PATH = os.path.join(BASE_DIR, "credentials")

mqtt_server = "broker.mqttdashboard.com"
topic_base = "serra"
topic_notification = "alarm"
topic_print = "cmd"

user_data = {}
_application = None
_loop = None

try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
except AttributeError:
    client = mqtt.Client()


def _send_telegram_sync(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"[TELEGRAM] Notifica inviata a {chat_id} (HTTP {resp.status})")
    except urllib.error.HTTPError as e:
        dettagli = e.read().decode("utf-8", errors="ignore")
        print(f"[TELEGRAM] Errore HTTP {e.code}: {dettagli}")
    except Exception as e:
        print(f"[TELEGRAM] Errore di connessione: {e}")


def on_connect(mqtt_client, userdata, flags, rc):
    print(f"[MQTT] Connesso al broker {mqtt_server} (rc={rc})")
    for u in list(user_data.values()):
        if u.logged and u.notification and u.dev_id:
            mqtt_client.subscribe(f"{topic_base}/{u.dev_id}/{topic_notification}")


def on_message(mqtt_client, userdata, msg):
    payload = msg.payload.decode("utf-8", errors="ignore").strip()
    parts = msg.topic.split("/")
    print(f"[MQTT] Ricevuto su {msg.topic}: {payload}")

    if len(parts) == 3 and parts[2] == topic_notification and payload == "1":
        dev_id = parts[1]
        for u in list(user_data.values()):
            if u.logged and u.notification and u.dev_id == dev_id and u.chat_id:
                testo = f"ATTENZIONE! Intrusione rilevata nella serra ({dev_id})!"
                if _application and _loop and _loop.is_running():
                    future = asyncio.run_coroutine_threadsafe(
                        _application.bot.send_message(chat_id=u.chat_id, text=testo),
                        _loop,
                    )
                    future.add_done_callback(
                        lambda f: print(f"[TELEGRAM] Errore async: {f.exception()}")
                        if f.exception()
                        else None
                    )
                elif _application:
                    _send_telegram_sync(_application.bot.token, u.chat_id, testo)


client.on_connect = on_connect
client.on_message = on_message


def init_mqtt(application, event_loop):
    global _application, _loop
    _application = application
    _loop = event_loop


def _ensure_connected():
    if not client.is_connected():
        client.connect(mqtt_server, 1883, 60)
        client.loop_start()


class User:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.chat_id = None
        self.dev_id = None
        self.logged = False
        self.notification = False

    def login(self, username, password, chat_id):
        with open(CREDENTIALS_PATH, "r", encoding="utf-8") as f:
            credentials = [line.strip().split(":") for line in f.readlines() if line.strip()]
        for cred in credentials:
            if len(cred) >= 3 and cred[0] == username and cred[1] == password:
                self.dev_id = cred[2]
                self.logged = True
                self.chat_id = chat_id
                break
        return self.logged

    def logout(self):
        if self.notification and self.dev_id:
            self.mute()
        self.logged = False
        return self.logged

    def notify(self):
        self.notification = True
        _ensure_connected()
        client.subscribe(f"{topic_base}/{self.dev_id}/{topic_notification}")

    def mute(self):
        if client.is_connected() and self.dev_id:
            client.unsubscribe(f"{topic_base}/{self.dev_id}/{topic_notification}")
        self.notification = False

    def publish_command(self, msg):
        _ensure_connected()
        client.publish(f"{topic_base}/{self.dev_id}/{topic_print}", msg)