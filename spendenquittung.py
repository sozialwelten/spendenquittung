#!/usr/bin/env python3
"""Korrigiert maschinell erstellte Zuwendungsbestätigungen aus jVerein.

Für jede übergebene PDF entsteht daneben eine Datei mit dem Zusatz
"_korrigiert". Das Skript
  - entfernt eine vorhandene digitale Signatur (die Datei wird danach neu signiert),
  - korrigiert Abweichungen vom amtlichen Wortlaut (Fugen-s bei Einkommensteuer
    und Körperschaftsteuer),
  - setzt den Hinweis auf die maschinelle Erstellung und deren Anzeige beim
    Finanzamt ein,
  - blendet eine eingescannte Unterschrift über der Unterschriftszeile ein,
  - setzt auf Wunsch ein neues Ausstellungsdatum.

Signiert wird danach wie bisher, etwa mit pyHanko.
"""

import argparse
import datetime
import os
import re
import sys

import pymupdf

KONFIG = os.path.expanduser("~/.config/spendenquittung")
UNTERSCHRIFT_STANDARD = os.path.join(KONFIG, "unterschrift.png")

KORREKTUREN = {
    "Einkommenssteuergesetzes": "Einkommensteuergesetzes",
    "Einkommenssteuergesetz": "Einkommensteuergesetz",
    "Körperschaftssteuergesetzes": "Körperschaftsteuergesetzes",
    "Körperschaftssteuergesetz": "Körperschaftsteuergesetz",
    "Körperschaftssteuerbescheid": "Körperschaftsteuerbescheid",
    "Körperschaftssteuerbescheides": "Körperschaftsteuerbescheides",
}

UNTERSCHRIFTSZEILE = "(Ort, Datum und Unterschrift des Zuwendungsempfängers)"


def lies_konfig():
    """Liest einfache SCHLUESSEL=Wert-Zeilen aus ~/.config/spendenquittung/konfig."""
    werte = {"FINANZAMT": "Gütersloh", "ANZEIGE_DATUM": "30.08.2026", "ORT": "Gütersloh"}
    pfad = os.path.join(KONFIG, "konfig")
    if os.path.exists(pfad):
        with open(pfad, encoding="utf-8") as f:
            for zeile in f:
                zeile = zeile.strip()
                if zeile and not zeile.startswith("#") and "=" in zeile:
                    k, v = zeile.split("=", 1)
                    werte[k.strip()] = v.strip()
    return werte


def unterschrift_pixmap(pfad):
    """Lädt das Unterschriftsbild und macht helle Flächen durchsichtig."""
    pix = pymupdf.Pixmap(pfad)
    if pix.alpha:
        # Vorhandene Transparenz auf weißen Grund legen, danach neu freistellen
        rgb = pymupdf.Pixmap(pymupdf.csRGB, pix) if pix.colorspace.n != 3 else pix
        n = rgb.n
        daten = bytearray()
        roh = bytes(rgb.samples)
        for i in range(0, len(roh), n):
            alpha = roh[i + n - 1]
            for k in range(3):
                daten.append((roh[i + k] * alpha + 255 * (255 - alpha)) // 255)
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix.width, pix.height, bytes(daten), 0)
    if pix.colorspace.n != 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    grau = pymupdf.Pixmap(pymupdf.csGRAY, pix)
    alpha = bytes(0 if g > 190 else 255 for g in grau.samples)
    mit_alpha = pymupdf.Pixmap(pix, 1)
    mit_alpha.set_alpha(alpha)
    return mit_alpha


def finde_span(seite, muster):
    for block in seite.get_text("dict")["blocks"]:
        for zeile in block.get("lines", []):
            for span in zeile["spans"]:
                if re.search(muster, span["text"]):
                    return span
    return None


def korrigiere(eingabe, ausgabe, unterschrift, datum, konfig):
    doc = pymupdf.open(eingabe)
    seite = doc[0]
    meldungen = []

    # 1. Vorhandene Signaturfelder entfernen
    for w in list(seite.widgets() or []):
        if w.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE:
            seite.delete_widget(w)
            meldungen.append("alte Signatur entfernt")

    # 2. Wortlaut korrigieren
    ersetzungen = []
    for wort in seite.get_text("words"):
        text = wort[4].strip(".,;:")
        if text in KORREKTUREN:
            rect = pymupdf.Rect(wort[:4])
            span = finde_span(seite, re.escape(text))
            groesse = span["size"] if span else 8.0
            ersetzungen.append((rect, KORREKTUREN[text], groesse, wort[4][len(text):]))
            seite.add_redact_annot(rect)
    # Datum der Ausstellung
    datum_span = finde_span(seite, r"^\s*%s, \d\d\.\d\d\.\d{4}\s*$" % re.escape(konfig["ORT"]))
    if datum and datum_span:
        seite.add_redact_annot(pymupdf.Rect(datum_span["bbox"]))
    seite.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)

    for rect, neu, groesse, rest in ersetzungen:
        breite = pymupdf.get_text_length(neu + rest, fontname="helv", fontsize=groesse)
        x = rect.x0 + max(0, (rect.width - breite) / 2)
        seite.insert_text((x, rect.y1 - groesse * 0.22), neu + rest,
                          fontname="helv", fontsize=groesse)
        meldungen.append(f"Wortlaut: {neu}")

    if datum and datum_span:
        b = datum_span["bbox"]
        seite.insert_text((b[0], b[3] - datum_span["size"] * 0.22),
                          f"{konfig['ORT']}, {datum}", fontname="hebo",
                          fontsize=datum_span["size"])
        meldungen.append(f"Datum: {datum}")

    # 3. Hinweis auf maschinelle Erstellung und Anzeige
    zeile = seite.search_for(UNTERSCHRIFTSZEILE)
    if not zeile:
        sys.exit(f"{eingabe}: Unterschriftszeile nicht gefunden, nichts geschrieben.")
    zeile = zeile[0]
    ort_datum = datum_span["bbox"] if datum_span else (zeile.x0, zeile.y0 - 25, zeile.x1, zeile.y0 - 16)
    hinweis = ("Diese Zuwendungsbestätigung wurde maschinell erstellt. Die maschinelle Erstellung "
               f"wurde dem Finanzamt {konfig['FINANZAMT']} am {konfig['ANZEIGE_DATUM']} angezeigt.")
    hinweis_rect = pymupdf.Rect(zeile.x0, ort_datum[1] - 34, 530, ort_datum[1] - 6)
    rest = seite.insert_textbox(hinweis_rect, hinweis, fontname="helv", fontsize=8)
    if rest < 0:
        sys.exit(f"{eingabe}: Hinweis passt nicht auf die Seite, nichts geschrieben.")
    meldungen.append("Hinweis auf Anzeige eingesetzt")

    # 4. Unterschrift einblenden, zwischen Datum und Punktlinie, rechts vom Datum
    if unterschrift:
        oben = ort_datum[1] - 4
        unten = zeile.y0 - 1
        links = max(ort_datum[2] + 15, zeile.x0 + 110)
        rect = pymupdf.Rect(links, oben, links + 150, unten)
        seite.insert_image(rect, pixmap=unterschrift_pixmap(unterschrift), keep_proportion=True)
        meldungen.append("Unterschrift eingeblendet")

    doc.save(ausgabe, garbage=3, deflate=True)
    return meldungen


def main():
    p = argparse.ArgumentParser(
        description="Korrigiert Zuwendungsbestätigungen aus jVerein: Wortlaut, Hinweis auf "
                    "die Anzeige beim Finanzamt, eingescannte Unterschrift.")
    p.add_argument("pdf", nargs="+", help="eine oder mehrere PDF-Dateien")
    p.add_argument("--unterschrift", default=UNTERSCHRIFT_STANDARD,
                   help=f"Bild der Unterschrift (Standard: {UNTERSCHRIFT_STANDARD})")
    p.add_argument("--ohne-unterschrift", action="store_true",
                   help="keine Unterschrift einblenden")
    p.add_argument("--datum", default=datetime.date.today().strftime("%d.%m.%Y"),
                   help="neues Ausstellungsdatum TT.MM.JJJJ (Standard: heute)")
    p.add_argument("--datum-behalten", action="store_true",
                   help="Ausstellungsdatum nicht ändern")
    a = p.parse_args()

    unterschrift = None if a.ohne_unterschrift else a.unterschrift
    if unterschrift and not os.path.exists(unterschrift):
        sys.exit(f"Unterschrift fehlt: {unterschrift}\n"
                 "Bild dort ablegen oder --ohne-unterschrift angeben.")
    datum = None if a.datum_behalten else a.datum
    konfig = lies_konfig()

    for eingabe in a.pdf:
        stamm = re.sub(r"_signiert$", "", os.path.splitext(eingabe)[0])
        ausgabe = stamm + "_korrigiert.pdf"
        meldungen = korrigiere(eingabe, ausgabe, unterschrift, datum, konfig)
        print(f"{os.path.basename(eingabe)} -> {os.path.basename(ausgabe)}")
        for m in meldungen:
            print(f"   {m}")


if __name__ == "__main__":
    main()
