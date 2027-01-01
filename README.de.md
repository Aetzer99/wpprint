# wpprint 1.0.0

**PDF-Stapeldruck für Linux** · [English](README.md)

Markiere PDFs und Archive in GNOME Dateien (Nautilus) und wähle den Drucker und die Einstellungen einmal für den ganzen Stapel. wpprint sendet jede PDF als eigenen Auftrag an CUPS. So beginnt auch beim Duplexdruck jedes Dokument auf einem neuen Blatt.

![Nautilus zeigt „PDF-Dateien drucken“ für eine PDF, ein ZIP- und ein TAR-Archiv.](screenshots/wpprint_NautilusKontextmenue_DE.png)

## Voraussetzungen

Getestet unter Ubuntu 24.04 und 26.04 mit grafischer Sitzung, Nautilus und einer eingerichteten CUPS-Warteschlange mit PDF-Unterstützung. Das DEB benötigt Python 3.9 oder neuer, PyGObject, GTK 4, pycups, Nautilus ab 43 und python3-nautilus ab 4.0. APT löst die [Paketabhängigkeiten](debian/control) auf. wpprint richtet keine Drucker ein.

## Installation

Lade `wpprint_1.0.0_all.deb` und `wpprint_1.0.0_all.deb.sha256` aus demselben Release in einen Ordner. Schließe laufende Dateiübertragungen ab. Führe im Downloadordner diese Befehle aus.

```bash
sha256sum -c wpprint_1.0.0_all.deb.sha256 &&
sudo apt install ./wpprint_1.0.0_all.deb &&
nautilus -q
```

Öffne Dateien erneut, damit Nautilus die Erweiterung lädt.

## Drucken

1. Markiere lokale PDFs, ZIP- oder TAR-Archive. Nautilus erkennt auch `.tar.gz`, `.tgz`, `.tar.bz2`, `.tbz`, `.tbz2`, `.tar.xz` und `.txz`. Wähle im Kontextmenü **PDF-Dateien drucken**. Alternativ öffnet `wpprint Bericht.pdf Anlagen.zip` denselben Dialog.
2. Prüfe die Liste. Alle PDFs sind vorausgewählt, auch aus Unterordnern der Archive. Die natürliche Sortierung setzt „Teil 2“ vor „Teil 10“. Bei gleichen Namen hilft die Herkunft. Wähle unerwünschte Dateien ab.
3. Wähle Drucker, Kopien und verfügbare Optionen wie Duplex. wpprint druckt alle Seiten der markierten Dokumente. Abbrechen im Dialog sendet keine Aufträge.

![wpprint mit sieben ausgewählten PDFs in natürlicher Reihenfolge und einer Kopie.](screenshots/wpprint_Hauptfenster_DE.png)

### Zwei Exemplare von A, B und C

| Einstellung | Reihenfolge |
| --- | --- |
| Standard, Kopien je Datei | A A B B C C |
| Gesamten Dateistapel zusammentragen | A B C A B C |

Die zweite Option ist ab zwei ausgewählten Dateien und zwei Kopien verfügbar. Sie wiederholt den Stapel mit je einer Kopie pro Auftrag. Das Zusammentragen innerhalb eines Dokuments ist dann gesperrt.

![Der Entwurf ist abgewählt. Die Vorschau zeigt zwei vollständige Durchläufe mit je sechs PDFs.](screenshots/wpprint_StapelweiseZusammentragen_DE.png)

Die Oberfläche ist bei deutscher Spracheinstellung deutsch, sonst englisch. System- und Treibertexte hängen von den installierten Übersetzungen ab.

Archive in Archiven werden übersprungen. Eine Passworteingabe ist nicht vorgesehen. Verwende vertrauenswürdige Archive und plane Platz für die entpackten PDFs ein. Temporäre Dateien werden nach Abschluss oder Abbruch entfernt. Bei einem Übertragungsfehler stoppt wpprint. Prüfe vor einem erneuten Versuch die Warteschlange, da bereits bestätigte Aufträge weiterlaufen können.

## Selbst bauen und testen

Installiere neben den Laufzeitabhängigkeiten die Werkzeuge mit `sudo apt install build-essential dpkg-dev debhelper python3-cairo`. Im entpackten Quellverzeichnis erzeugt der erste Befehl DEB und SHA256-Datei. Der zweite prüft beide ohne Installation. Die zehn Regressionstests verwenden erzeugte Beispieldaten und einen lokalen Unix-Socket. Sie benötigen keinen Drucker. Die Fehlermeldungen werden auf Deutsch geprüft.

```bash
./bauen.sh
/usr/bin/python3 -B tests/paket.py
LANGUAGE=de PYTHONPATH=src /usr/bin/python3 -B -m unittest discover -s tests -v
```

## Deinstallation

Schließe Druckdialoge und Dateiübertragungen ab. Öffne Dateien nach diesen Befehlen erneut.

```bash
sudo apt purge wpprint &&
nautilus -q
```

## Kontakt

Für Fragen, Fehlermeldungen und Vorschläge nutze bitte [GitHub Issues](https://github.com/Aetzer99/wpprint/issues). Die Beiträge sind öffentlich. Entferne persönliche Angaben und vertrauliche Dokumente vor dem Absenden.

## Lizenz

Copyright © 2027 Wolfgang Probst. [GNU GPL Version 3](LICENSE) (GPL-3.0-only), ohne Gewährleistung. [Hinweise zu externen Komponenten](THIRD_PARTY.md).
