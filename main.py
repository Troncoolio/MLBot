import sys, time, schedule
from config import INTERVALO_MINUTOS
from scraper import buscar_ofertas, enviar_desde_archivos
from logger import logger

def ronda():
    logger.info("Escaneando")
    try:
        total = buscar_ofertas()
        logger.info(f"Ronda completa, ofertas enviadas: {total}")
    except Exception as e:
        # Un error en una ronda no debe detener el bot
        logger.exception(f"Error en la ronda: {e}")

# Modo manual: python main.py --archivo ofertas.html [otra.html ...]
if "--archivo" in sys.argv:
    rutas = sys.argv[sys.argv.index("--archivo") + 1:]
    if not rutas:
        sys.exit("Uso: python main.py --archivo pagina_guardada.html")
    total = enviar_desde_archivos(rutas)
    logger.info(f"Listo, ofertas enviadas: {total}")
    sys.exit(0)

# Modo una sola ronda (GitHub Actions / cron): python main.py --once
if "--once" in sys.argv:
    ronda()
    sys.exit(0)

schedule.every().day.at("08:30").do(ronda)
schedule.every().day.at("10:40").do(ronda)
schedule.every().day.at("12:50").do(ronda)
schedule.every().day.at("13:30").do(ronda)
schedule.every().day.at("19:30").do(ronda)
schedule.every().day.at("22:25").do(ronda)


logger.info("Iniciado, espera horario")

ronda()

while True:
    schedule.run_pending()
    time.sleep(60)