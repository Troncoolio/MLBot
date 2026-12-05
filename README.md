# MLBot
Developed an automated web scraping bot designed to efficiently extract, parse, and structure offer data from Mercado Libre. The main goal of this project was to automate the tedious process of manual searching by gathering real-time listings into an organized format sended via telegram.

Desarrollo de un bot que hace web scraping diseñado para que eficientemente extraiga, lea y estructure ofertas de Mercado Libre. La meta principal del proyecto es automatizar el tedioso proceso manual de buscar ofertas en esta plataforma, las cuales se envian via telegram

Key Features & Functionality:

Automated Data Extraction: Developed python scripts using standard web parsing libraries to target specific HTML structures and extract relevant information (titles, links, and descriptions).

Data Cleansing: Implemented data filtering logic to ensure duplicates were removed and only clean, relevant URLs and details were preserved.

Autonomous Execution: Designed to handle standard web structures efficiently, laying the groundwork for scheduled automation tasks.

Technical Stack:

Language: Python

Core Concepts: HTML parsing, DOM traversal, and automation workflows.

## Uso en Mac (modo manual)

Mercado Libre responde con verificación de cuenta o captcha a los navegadores automatizados, así que tú abres las ofertas y el bot se encarga del resto: filtra por descuento, evita repetidas, arma el link de afiliado y envía a Telegram.

**Instalar (una sola vez).** Descarga el repo fuera de Documentos, Escritorio y Descargas:
```bash
cd ~ && git clone https://github.com/Troncoolio/MLBot.git && cd MLBot
```
```bash
bash mac/instalar.sh
```

**Cada vez que quieras enviar ofertas:**
1. En Chrome abre https://www.mercadolibre.com.mx/ofertas y baja hasta el final para que carguen todas.
2. Guarda con **Cmd+S** y elige el formato **"Página web, solo HTML"**. Si eliges "completa", las imágenes no se envían.
3. En la Terminal, dentro de `~/MLBot`:
   ```bash
   bash mac/enviar.sh
   ```
   Toma el `.html` más reciente de Descargas o Escritorio. También puedes pasarle archivos: `bash mac/enviar.sh pagina1.html pagina2.html`.

Envía hasta 10 ofertas por vez (`MAX_PRODUCTOS_PER_ROUND` en `config.py`). Las que ya se enviaron quedan en `enviados.json` y no se repiten.

- Registro: `tail -f bot.log`
- Actualizar: `git pull && bash mac/instalar.sh`
- Rondas automáticas con el navegador (hoy topan con captcha): `bash mac/instalar.sh --programar`; para quitarlas, `bash mac/desinstalar.sh`

## GitHub Actions

El workflow `.github/workflows/bot.yml` sigue disponible para correrlo a mano (**Actions → MLBot ofertas → Run workflow**), pero su horario está desactivado porque Mercado Libre bloquea a GitHub.

Una sola ronda: `python main.py --once` · modo continuo: `python main.py` · desde archivos: `python main.py --archivo pagina.html`.
