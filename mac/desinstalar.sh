#!/bin/bash
# Quita la tarea programada de MLBot (no borra el código ni el .env).
LABEL="com.mlbot.ofertas"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
echo "✅ Tarea programada eliminada."
