#!/usr/bin/env bash
# Installiert spendenquittung nach ~/.local/share/spendenquittung und legt den Alias an.
set -euo pipefail
QUELLE="$(cd "$(dirname "$0")" && pwd)"
ZIEL="$HOME/.local/share/spendenquittung"
mkdir -p "$ZIEL" "$HOME/.config/spendenquittung"
cp "$QUELLE/spendenquittung.py" "$ZIEL/"
if [ ! -x "$ZIEL/venv/bin/python" ]; then
  python3 -m venv "$ZIEL/venv" || { echo "venv fehlt: sudo apt install python3-venv, dann erneut starten"; exit 1; }
fi
"$ZIEL/venv/bin/pip" install -q --upgrade pip pymupdf
ALIAS="alias spendenquittung='$ZIEL/venv/bin/python $ZIEL/spendenquittung.py'"
touch "$HOME/.bash_aliases"
grep -q "^alias spendenquittung=" "$HOME/.bash_aliases" || echo "$ALIAS" >> "$HOME/.bash_aliases"
echo "installiert: $ZIEL"
echo "Alias: spendenquittung (neues Terminal oder: source ~/.bash_aliases)"
[ -f "$HOME/.config/spendenquittung/unterschrift.png" ] || echo "Unterschrift fehlt noch: ~/.config/spendenquittung/unterschrift.png"
