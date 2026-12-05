#!/bin/bash
# Instala MLBot en una Mac.
#   bash mac/instalar.sh              -> instala (para usar mac/enviar.sh)
#   bash mac/instalar.sh --programar  -> además programa rondas automáticas a las
#       08:30, 10:40, 12:50, 13:30, 19:30 y 22:25. OJO: hoy Mercado Libre responde
#       con verificación/captcha a los navegadores automatizados.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.mlbot.ofertas"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
VENV="$REPO/.venv"

echo "📁 Carpeta del bot: $REPO"

# macOS no deja que las tareas programadas lean Documentos, Escritorio ni Descargas.
case "$REPO" in
  "$HOME/Documents"*|"$HOME/Desktop"*|"$HOME/Downloads"*)
    echo "❌ El bot está dentro de Documentos, Escritorio o Descargas."
    echo "   macOS bloquea ahí las tareas programadas. Muévelo a tu carpeta personal:"
    echo "     mv \"$REPO\" ~/MLBot && cd ~/MLBot && bash mac/instalar.sh"
    exit 1;;
esac

# 1. Python (3.9 o más nuevo)
PY=""
for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    PY="$(command -v "$c")"; break
  fi
done
if [ -z "$PY" ]; then
  echo "❌ No encontré Python 3.9+. Instálalo con:  brew install python"
  echo "   (o desde https://www.python.org/downloads/macos/) y vuelve a correr este script."
  exit 1
fi
echo "🐍 Usando $PY ($("$PY" --version))"

# 2. Entorno virtual, dependencias y Chromium
[ -d "$VENV" ] || "$PY" -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$REPO/requirements.txt"

# Las versiones nuevas de Playwright no corren en macOS antiguos
# ("Symbol not found ... libc++"). Si falla, se prueban versiones anteriores.
playwright_ok() { "$VENV/bin/python" -m playwright --version >/dev/null 2>&1; }
if ! playwright_ok; then
  for v in 1.48.2 1.42.0; do
    echo "⚠️  Playwright no funciona en este macOS, probando la versión $v..."
    if "$VENV/bin/pip" install -q "playwright==$v" && playwright_ok; then break; fi
  done
fi
if ! playwright_ok; then
  echo "❌ Ninguna versión de Playwright funcionó en este macOS ($(sw_vers -productVersion 2>/dev/null))."
  echo "   Copia este mensaje y el error de arriba para revisarlo."
  exit 1
fi
echo "🎭 $("$VENV/bin/python" -m playwright --version)"
"$VENV/bin/python" -m playwright install chromium

# 3. Archivo .env con los datos de Telegram
if [ ! -f "$REPO/.env" ] || ! grep -q '^TOKEN_TELEGRAM=.' "$REPO/.env" || ! grep -q '^CHAT_ID=.' "$REPO/.env"; then
  echo
  echo "🔑 Falta configurar Telegram (se guarda solo en $REPO/.env, que no se sube a GitHub)."
  read -r -s -p "   Pega el token del bot (no se verá al escribir): " TOKEN; echo
  read -r -p "   CHAT_ID del canal (con el signo -): " CHAT
  {
    echo "TOKEN_TELEGRAM=$TOKEN"
    echo "CHAT_ID=$CHAT"
  } > "$REPO/.env"
  chmod 600 "$REPO/.env"
fi

if [ "${1:-}" != "--programar" ]; then
  echo
  echo "✅ Instalado. Para enviar ofertas:"
  echo "   1. En Chrome abre https://www.mercadolibre.com.mx/ofertas y baja hasta el final."
  echo "   2. Guarda con Cmd+S, formato \"Página web, solo HTML\"."
  echo "   3. Corre:  bash mac/enviar.sh"
  exit 0
fi

# 4. Tarea programada (launchd). Si la Mac está dormida a la hora,
#    la ronda se ejecuta en cuanto despierta.
mkdir -p "$HOME/Library/LaunchAgents" "$REPO/logs"
horario=""
for hm in 08:30 10:40 12:50 13:30 19:30 22:25; do
  h=$((10#${hm%:*})); m=$((10#${hm#*:}))
  horario+="    <dict><key>Hour</key><integer>$h</integer><key>Minute</key><integer>$m</integer></dict>
"
done

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$VENV/bin/python</string>
    <string>$REPO/main.py</string>
    <string>--once</string>
  </array>
  <key>WorkingDirectory</key><string>$REPO</string>
  <key>StartCalendarInterval</key>
  <array>
$horario  </array>
  <key>StandardOutPath</key><string>$REPO/logs/launchd.log</string>
  <key>StandardErrorPath</key><string>$REPO/logs/launchd.log</string>
</dict>
</plist>
PLIST
plutil -lint "$PLIST" >/dev/null

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

echo
echo "✅ Listo. El bot correrá solo a las 08:30, 10:40, 12:50, 13:30, 19:30 y 22:25."
echo "   Probar ahora:      launchctl kickstart gui/$(id -u)/$LABEL"
echo "   Ver el registro:   tail -f \"$REPO/bot.log\""
echo "   Desinstalar:       bash mac/desinstalar.sh"
