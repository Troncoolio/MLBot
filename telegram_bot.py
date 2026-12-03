import requests
from config import TOKEN_TELEGRAM, CHAT_ID
from logger import logger

API = f"https://api.telegram.org/bot{TOKEN_TELEGRAM}"
MAX_CAPTION = 1024


def _post(metodo, data):
    try:
        r = requests.post(f"{API}/{metodo}", data=data, timeout=15)
    except requests.RequestException as e:
        logger.error(f"Telegram {metodo} falló: {e}")
        return False
    if r.status_code != 200:
        logger.error(f"Telegram {metodo} respondió {r.status_code}: {r.text[:300]}")
        return False
    return True


def enviar_mensaje(msg):
    return _post("sendMessage", {
        "chat_id": CHAT_ID,
        "text": msg,
        "parse_mode": "HTML",
    })


def enviar_foto(msg, imagen_url):
    if not TOKEN_TELEGRAM or not CHAT_ID:
        logger.error("Faltan TOKEN_TELEGRAM o CHAT_ID en el entorno (.env)")
        return False
    # Sin imagen válida o caption demasiado largo: se envía como texto.
    if imagen_url and len(msg) <= MAX_CAPTION:
        if _post("sendPhoto", {
            "chat_id": CHAT_ID,
            "photo": imagen_url,
            "caption": msg,
            "parse_mode": "HTML",
        }):
            return True
        logger.info("Reintentando como mensaje de texto")
    return enviar_mensaje(msg)
