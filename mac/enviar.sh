#!/bin/bash
# Envía a Telegram las ofertas de una página de Mercado Libre guardada desde el navegador.
#   bash mac/enviar.sh                 -> usa el .html más reciente de Descargas o Escritorio
#   bash mac/enviar.sh archivo.html    -> usa ese archivo (puedes arrastrarlo a la Terminal)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="$REPO/.venv/bin/python"
[ -x "$PY" ] || { echo "❌ Primero corre: bash mac/instalar.sh"; exit 1; }

if [ $# -gt 0 ]; then
  ARCHIVOS=("$@")
else
  ULTIMO="$(ls -t "$HOME"/Downloads/*.htm* "$HOME"/Desktop/*.htm* 2>/dev/null | head -1 || true)"
  if [ -z "$ULTIMO" ]; then
    echo "❌ No encontré ninguna página guardada (.html) en Descargas ni en Escritorio."
    echo "   En Chrome: abre las ofertas, baja hasta el final y guarda con Cmd+S"
    echo "   eligiendo el formato \"Página web, solo HTML\"."
    exit 1
  fi
  echo "📄 Usando: $ULTIMO ($(stat -f '%Sm' -t '%d/%m %H:%M' "$ULTIMO" 2>/dev/null || echo 'sin fecha'))"
  ARCHIVOS=("$ULTIMO")
fi

cd "$REPO"
"$PY" main.py --archivo "${ARCHIVOS[@]}"
