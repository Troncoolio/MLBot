import html
import time
import os
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from config import DESCUENTO_MINIMO, MAX_PRODUCTOS_PER_ROUND
from afiliados import agregar_afiliado
from telegram_bot import enviar_foto
from storage import cargar_enviados, guardar_enviados
from logger import logger

ya_enviados = cargar_enviados()

CHROME_MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PERFIL_DIR = os.getenv("PERFIL_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "perfil_navegador"))


def crear_browser(p):
    """Devuelve (browser, context). browser es None con perfil persistente."""
    # Headless por defecto (servidores sin pantalla). HEADLESS=0 para ver el navegador.
    headless = os.getenv("HEADLESS", "1").lower() not in ("0", "false", "no")
    opciones = {
        "headless": headless,
        "locale": "es-MX",
        "args": ["--lang=es-MX"],
    }

    # Navegador: CHROMIUM_PATH si se indica; si no, Google Chrome instalado
    # (se parece más a un navegador normal); si no hay, el Chromium de Playwright.
    chromium_path = os.getenv("CHROMIUM_PATH")
    if chromium_path and os.path.exists(chromium_path):
        opciones["executable_path"] = chromium_path
    elif os.getenv("USAR_CHROME", "1") != "0" and os.path.exists(CHROME_MAC):
        opciones["channel"] = "chrome"

    # Sin user_agent falso: uno que no coincide con la versión real delata al bot.
    if os.getenv("PERFIL_PERSISTENTE", "1") != "0":
        # Perfil propio que conserva cookies entre rondas.
        os.makedirs(PERFIL_DIR, exist_ok=True)
        context = p.chromium.launch_persistent_context(PERFIL_DIR, **opciones)
        logger.info(f"Navegador: {opciones.get('channel') or opciones.get('executable_path') or 'chromium de Playwright'} (perfil persistente)")
        return None, context

    locale = opciones.pop("locale")
    browser = p.chromium.launch(**opciones)
    context = browser.new_context(locale=locale)
    return browser, context

def extraer_productos(soup):
    """Lee las tarjetas de producto de una página de ofertas de Mercado Libre."""
    productos = []
    for prod in soup.find_all("div", class_="poly-card"):
        try:
            titulo_tag = prod.find("a", class_="poly-component__title")
            if not titulo_tag:
                continue
            titulo = titulo_tag.text.strip()
            link = titulo_tag.get("href", "")
            if not link:
                continue

            imagen_tag = prod.find("img", class_="poly-component__picture")
            imagen_url = ""
            if imagen_tag:
                imagen_url = imagen_tag.get("data-src") or imagen_tag.get("src", "")
                if not imagen_url.startswith("http"):
                    imagen_url = ""

            precio_tag = prod.find("div", class_="poly-price__current")
            if not precio_tag:
                continue
            fraccion = precio_tag.find("span", class_="andes-money-amount__fraction")
            if not fraccion:
                continue
            precio = int(fraccion.text.strip().replace(",", "").replace(".", ""))

            precio_original = None
            precio_original_tag = prod.find("s", class_="andes-money-amount--previous")
            if precio_original_tag:
                po = precio_original_tag.find("span", class_="andes-money-amount__fraction")
                if po:
                    precio_original = int(po.text.strip().replace(",", "").replace(".", ""))

            descuento = 0
            descuento_tag = prod.find("span", class_="andes-money-amount__discount")
            if descuento_tag:
                texto_limpio = "".join(filter(str.isdigit, descuento_tag.text.strip()))
                if texto_limpio:
                    descuento = int(texto_limpio)
            elif precio_original and precio_original > 0:
                descuento = round(100 - (precio / precio_original * 100))

            productos.append({
                "titulo": titulo, "link": link, "imagen": imagen_url,
                "precio": precio, "precio_original": precio_original,
                "descuento": descuento,
            })
        except Exception as e:
            logger.error(f"Error procesando producto: {e}")
    return productos


def enviar_ofertas(productos, limite):
    """Envía a Telegram las ofertas nuevas con descuento suficiente. Devuelve cuántas envió."""
    enviadas = 0
    for p in productos:
        if enviadas >= limite:
            logger.info(f"Limite de {MAX_PRODUCTOS_PER_ROUND}")
            break
        link_limpio = p["link"].split("#")[0].split("?")[0]
        if link_limpio in ya_enviados:
            continue
        logger.info(f"    {p['titulo'][:40]} | ${p['precio']:,} | {p['descuento']}% OFF")
        if p["descuento"] < DESCUENTO_MINIMO:
            continue

        link_afiliado = agregar_afiliado(p["link"])
        de = f"De: ${p['precio_original']:,} a " if p["precio_original"] else ""
        caption = (
            f"📦 {html.escape(p['titulo'])}\n"
            f"{de}${p['precio']:,}\n"
            f"📉 Descuento: {p['descuento']}%\n"
            f"🔗 {html.escape(link_afiliado)}"
        )
        try:
            ok = enviar_foto(caption, p["imagen"])
        except Exception as e:
            logger.error(f"Error enviando a Telegram: {e}")
            ok = False
        if ok:
            ya_enviados.add(link_limpio)
            guardar_enviados(ya_enviados)
            logger.info(f"✅ ENVIADO: {p['titulo'][:40]} | {p['descuento']}% OFF")
            enviadas += 1
            time.sleep(1)
    return enviadas


def enviar_desde_archivos(rutas, limite=MAX_PRODUCTOS_PER_ROUND):
    """Modo manual: lee páginas de ofertas guardadas desde el navegador (.html)."""
    enviadas = 0
    for ruta in rutas:
        try:
            with open(ruta, encoding="utf-8", errors="replace") as f:
                soup = BeautifulSoup(f.read(), "html.parser")
        except OSError as e:
            logger.error(f"No se pudo leer {ruta}: {e}")
            continue
        productos = extraer_productos(soup)
        logger.info(f"{os.path.basename(ruta)}: {len(productos)} productos")
        if not productos:
            logger.warning("  No encontré productos. ¿Guardaste la página de ofertas como "
                           "'Página web, solo HTML' después de bajar hasta el final?")
        enviadas += enviar_ofertas(productos, limite - enviadas)
        if enviadas >= limite:
            break
    return enviadas


def buscar_ofertas():
    ofertas = 0

    with sync_playwright() as pw:
        try:
            browser, context = crear_browser(pw)
        except Exception as e:
            logger.error(f"No se pudo iniciar el navegador: {e}")
            return ofertas
        page = context.pages[0] if context.pages else context.new_page()

        try:
            for pagina in range(1, 6):
                url = f"https://www.mercadolibre.com.mx/ofertas?page={pagina}"
                logger.info(f"Escaneando página {pagina}")
                page.goto(url, timeout=60000, wait_until="domcontentloaded")
                page.wait_for_timeout(5000)

                for _ in range(5):
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(2000)

                soup = BeautifulSoup(page.content(), "html.parser")
                productos = extraer_productos(soup)
                logger.info(f"  Página {pagina}: {len(productos)} productos")
                if not productos:
                    # Diagnóstico: qué página devolvió Mercado Libre realmente
                    texto = " ".join(soup.get_text(" ").split())[:300]
                    logger.warning(f"  Sin productos. URL final: {page.url} | Título: {page.title()!r}")
                    logger.warning(f"  Texto de la página: {texto}")
                    try:
                        page.screenshot(path=f"debug_pagina{pagina}.png", full_page=False)
                    except Exception as e:
                        logger.warning(f"  No se pudo guardar captura: {e}")

                ofertas += enviar_ofertas(productos, MAX_PRODUCTOS_PER_ROUND - ofertas)
                if ofertas >= MAX_PRODUCTOS_PER_ROUND:
                    break
                time.sleep(3)

        except Exception as e:
            logger.error(f"Error general: {e}")
        finally:
            context.close()
            if browser:
                browser.close()

    return ofertas
