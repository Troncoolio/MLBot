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
                productos = soup.find_all("div", class_="poly-card")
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

                for prod in productos:
                    try:
                        titulo_tag = prod.find("a", class_="poly-component__title")
                        if not titulo_tag:
                            continue
                        titulo = titulo_tag.text.strip()
                        link = titulo_tag.get("href", "")
                        if not link:
                            continue

                        link_limpio = link.split("#")[0].split("?")[0]
                        if link_limpio in ya_enviados:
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

                        precio_original_tag = prod.find("s", class_="andes-money-amount--previous")
                        precio_original = None
                        if precio_original_tag:
                            po = precio_original_tag.find("span", class_="andes-money-amount__fraction")
                            if po:
                                precio_original = int(po.text.strip().replace(",", "").replace(".", ""))

                        descuento = 0
                        descuento_tag = prod.find("span", class_="andes-money-amount__discount")
                        if descuento_tag:
                            texto_limpio = ''.join(filter(str.isdigit, descuento_tag.text.strip()))
                            if texto_limpio:
                                descuento = int(texto_limpio)
                        elif precio_original and precio_original > 0:
                            descuento = round(100 - (precio / precio_original * 100))

                        logger.info(f"    {titulo[:40]} | ${precio:,} | {descuento}% OFF")

                        if descuento >= DESCUENTO_MINIMO:
                            link_afiliado = agregar_afiliado(link)
                            caption = (
                                f"📦 {html.escape(titulo)}\n"
                                f"{'De: $' + f'{precio_original:,}' + ' a ' if precio_original else ''}"
                                f"${precio:,}\n"
                                f"📉 Descuento: {descuento}%\n"
                                f"🔗 {html.escape(link_afiliado)}"
                            )
                            if enviar_foto(caption, imagen_url):
                                ya_enviados.add(link_limpio)
                                guardar_enviados(ya_enviados)
                                logger.info(f"✅ ENVIADO: {titulo[:40]} | {descuento}% OFF")
                                ofertas += 1
                                time.sleep(1)

                                if ofertas >= MAX_PRODUCTOS_PER_ROUND:
                                    logger.info(f"Limite de {MAX_PRODUCTOS_PER_ROUND}")
                                    return ofertas

                    except Exception as e:
                        logger.error(f"Error procesando producto: {e}")
                        continue

                time.sleep(3)

        except Exception as e:
            logger.error(f"Error general: {e}")
        finally:
            context.close()
            if browser:
                browser.close()

    return ofertas