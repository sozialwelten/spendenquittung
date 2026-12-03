#!/usr/bin/env bash
# Installiert spendenquittung nach ~/.local/share/spendenquittung und legt den Alias an.
# Erneut ausführen, um eine neue Fassung aus dem Repo zu übernehmen.
set -euo pipefail
QUELLE="$(cd "$(dirname "$0")" && pwd)"
ZIEL="$HOME/.local/share/spendenquittung"
mkdir -p "$ZIEL" "$HOME/.config/spendenquittung"
cp "$QUELLE/spendenquittung.py" "$QUELLE/requirements.txt" "$ZIEL/"
python3 -c 'import venv, ensurepip' 2>/dev/null || { echo "venv fehlt: sudo apt install python3-venv, dann erneut starten"; exit 1; }

# Startskript: prüft vor jedem Aufruf, ob die Python-Umgebung zur Python-Version
# des Systems passt, und legt sie sonst neu an, etwa nach einem Systemupgrade.
cat > "$ZIEL/spendenquittung" <<'START'
#!/usr/bin/env bash
set -euo pipefail
ZIEL="$HOME/.local/share/spendenquittung"
soll=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
ist=$(sed -n 's/^version[_info]* *= *\([0-9]*\.[0-9]*\).*/\1/p' "$ZIEL/venv/pyvenv.cfg" 2>/dev/null | head -1 || true)
if [ "$ist" != "$soll" ]; then
  echo "Python-Umgebung passt nicht zu Python $soll (bisher ${ist:-keine}), wird neu angelegt …" >&2
  python3 -m venv --clear "$ZIEL/venv"
  "$ZIEL/venv/bin/pip" install -q --disable-pip-version-check -r "$ZIEL/requirements.txt"
  echo "Python-Umgebung neu angelegt." >&2
fi
exec "$ZIEL/venv/bin/python" "$ZIEL/spendenquittung.py" "$@"
START
chmod +x "$ZIEL/spendenquittung"
"$ZIEL/spendenquittung" --help > /dev/null
"$ZIEL/venv/bin/pip" install -q --disable-pip-version-check -r "$ZIEL/requirements.txt"

ALIAS="alias spendenquittung='$ZIEL/spendenquittung'"
touch "$HOME/.bash_aliases"
if grep -q "^alias spendenquittung=" "$HOME/.bash_aliases"; then
  sed -i "s|^alias spendenquittung=.*|$ALIAS|" "$HOME/.bash_aliases"
else
  echo "$ALIAS" >> "$HOME/.bash_aliases"
fi
echo "installiert: $ZIEL"
echo "Alias: spendenquittung (neues Terminal oder: source ~/.bash_aliases)"
[ -f "$HOME/.config/spendenquittung/unterschrift.png" ] || echo "Unterschrift fehlt noch: ~/.config/spendenquittung/unterschrift.png"
