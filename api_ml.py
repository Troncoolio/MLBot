"""Cliente mínimo de la API oficial de Mercado Libre (OAuth + GET).

Datos en .env (nunca en el código):
    ML_CLIENT_ID=...
    ML_CLIENT_SECRET=...
    ML_REDIRECT_URI=https://www.google.com   (la misma que pusiste al crear la app)

Los tokens se guardan en .ml_tokens.json (no se sube a GitHub).
"""
import json
import os
import time
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

load_dotenv()

API = "https://api.mercadolibre.com"
AUTH_URL = "https://auth.mercadolibre.com.mx/authorization"
TOKENS_PATH = os.getenv(
    "ML_TOKENS_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), ".ml_tokens.json"),
)


def _credenciales():
    cid = os.getenv("ML_CLIENT_ID")
    secret = os.getenv("ML_CLIENT_SECRET")
    if not cid or not secret:
        raise SystemExit("Faltan ML_CLIENT_ID y ML_CLIENT_SECRET en el archivo .env")
    return cid, secret


def _guardar(tokens):
    tokens["expira"] = time.time() + int(tokens.get("expires_in", 21600)) - 300
    with open(TOKENS_PATH, "w") as f:
        json.dump(tokens, f)
    os.chmod(TOKENS_PATH, 0o600)
    return tokens


def _cargar():
    if os.path.exists(TOKENS_PATH):
        with open(TOKENS_PATH) as f:
            return json.load(f)
    return None


def _pedir_token(datos):
    r = requests.post(f"{API}/oauth/token", data=datos,
                      headers={"accept": "application/json"}, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"OAuth {r.status_code}: {r.text[:300]}")
    return _guardar(r.json())


def url_login():
    cid, _ = _credenciales()
    redirect = os.getenv("ML_REDIRECT_URI", "https://www.google.com")
    return f"{AUTH_URL}?" + urlencode({
        "response_type": "code", "client_id": cid, "redirect_uri": redirect,
    })


def login_con_codigo(code):
    """Cambia el código TG-... (de la URL de redirección) por tokens de usuario."""
    cid, secret = _credenciales()
    return _pedir_token({
        "grant_type": "authorization_code", "client_id": cid,
        "client_secret": secret, "code": code.strip(),
        "redirect_uri": os.getenv("ML_REDIRECT_URI", "https://www.google.com"),
    })


def token_de_app():
    """Token de la app sin usuario (client_credentials)."""
    cid, secret = _credenciales()
    return _pedir_token({
        "grant_type": "client_credentials", "client_id": cid, "client_secret": secret,
    })


def access_token():
    """Token vigente: usa el guardado, lo renueva si caducó o pide uno de app."""
    tokens = _cargar()
    if tokens and tokens.get("expira", 0) > time.time():
        return tokens["access_token"]
    if tokens and tokens.get("refresh_token"):
        cid, secret = _credenciales()
        try:
            return _pedir_token({
                "grant_type": "refresh_token", "client_id": cid,
                "client_secret": secret, "refresh_token": tokens["refresh_token"],
            })["access_token"]
        except RuntimeError:
            pass
    return token_de_app()["access_token"]


def get(ruta, **params):
    """GET autenticado. Devuelve (status, json o texto)."""
    r = requests.get(f"{API}{ruta}", params=params or None, timeout=20,
                     headers={"Authorization": f"Bearer {access_token()}"})
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, r.text
