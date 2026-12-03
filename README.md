# spendenquittung

Korrigiert maschinell erstellte Zuwendungsbestätigungen (Spendenquittungen) aus jVerein, bevor sie signiert werden.

Für jede PDF entsteht daneben eine Datei mit dem Zusatz `_korrigiert`. Das Skript

- entfernt eine vorhandene digitale Signatur, damit die Datei neu signiert werden kann,
- korrigiert Abweichungen vom amtlichen Wortlaut (Fugen-s bei „Einkommensteuer“ und „Körperschaftsteuer“),
- setzt den Hinweis auf die maschinelle Erstellung und deren Anzeige beim Finanzamt ein (R 10b.1 Abs. 4 EStR),
- blendet eine eingescannte Unterschrift über der Unterschriftszeile ein,
- setzt das Ausstellungsdatum auf heute oder ein angegebenes Datum.

## Installation

```bash
./install.sh
```

Legt eine eigene Python-Umgebung mit PyMuPDF unter `~/.local/share/spendenquittung` an und ergänzt in `~/.bash_aliases` den Alias `spendenquittung`. Der Alias ruft ein kleines Startskript auf. Es prüft vor jedem Aufruf, ob die Python-Umgebung zur Python-Version des Systems passt, und legt sie nach einem Systemupgrade selbst neu an. Für eine neue Fassung aus dem Repo `./install.sh` erneut ausführen.

Die Unterschrift gehört als Bild nach `~/.config/spendenquittung/unterschrift.png`. Helle Flächen werden beim Einblenden durchsichtig.

Finanzamt, Datum der Anzeige und Ort lassen sich in `~/.config/spendenquittung/konfig` festlegen:

```
FINANZAMT=Gütersloh
ANZEIGE_DATUM=30.08.2026
ORT=Gütersloh
```

## Benutzung

```bash
spendenquittung Spendenbescheinigung-*.pdf
spendenquittung --datum-behalten datei.pdf
spendenquittung --ohne-unterschrift datei.pdf
```

Danach die `_korrigiert.pdf` wie gewohnt signieren, etwa mit pyHanko.

## Lizenz

MIT
