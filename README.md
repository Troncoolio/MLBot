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

## Correr el bot en una Mac (gratis)

Mercado Libre bloquea a los servidores en la nube (GitHub, AWS, Oracle…), así que el bot corre en tu Mac con tu internet de casa.

1. Descarga el repo **fuera** de Documentos, Escritorio y Descargas (macOS bloquea ahí las tareas programadas):
   ```bash
   cd ~ && git clone https://github.com/Troncoolio/MLBot.git && cd MLBot
   ```
2. Instala y programa el bot (te pedirá el token y el CHAT_ID la primera vez):
   ```bash
   bash mac/instalar.sh
   ```
3. Pruébalo sin esperar al horario:
   ```bash
   launchctl kickstart gui/$(id -u)/com.mlbot.ofertas
   ```

Corre solo a las 08:30, 10:40, 12:50, 13:30, 19:30 y 22:25 (hora de la Mac). Si la Mac está dormida a esa hora, la ronda se ejecuta al despertar; si está apagada, se salta.

- Registro: `tail -f bot.log`
- Actualizar: `git pull && bash mac/instalar.sh`
- Quitar la tarea: `bash mac/desinstalar.sh`

## GitHub Actions

El workflow `.github/workflows/bot.yml` sigue disponible para correrlo a mano (**Actions → MLBot ofertas → Run workflow**), pero su horario está desactivado porque Mercado Libre bloquea a GitHub.

Una sola ronda: `python main.py --once` · modo continuo: `python main.py`.
