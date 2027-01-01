# Externe Komponenten / Third-party notices

wpprint verwendet die folgenden separat installierten Komponenten. Ihre Quellen, Bibliotheken und Übersetzungskataloge sind nicht im Paket enthalten. Die Lizenz von wpprint gilt für die eigenen Projektdateien. Der Lizenztext in [LICENSE](LICENSE) unterliegt den darin genannten Kopierbedingungen der Free Software Foundation.

wpprint uses the following separately installed components. Their source, libraries and translation catalogs are not bundled. The wpprint license covers the project's own files. The license document in [LICENSE](LICENSE) carries its own copying terms from the Free Software Foundation.

| Komponente / Component | Verwendung / Use | Hauptlizenz / Main license |
| --- | --- | --- |
| Python 3 | Laufzeit / Runtime | PSF License and component notices |
| GTK 4, GLib/Gio, Pango | Druckdialog / Print dialog | LGPL family |
| PyGObject | Python-Bindungen / Python bindings | LGPL-2.1-or-later |
| Nautilus | Dateimanager / File manager | GPL-3.0-or-later |
| nautilus-python | Erweiterungsschnittstelle / Extension API | GPL-2.0-or-later |
| pycups | Auftragsübergabe / Job submission | GPL-2.0-or-later |
| CUPS | Drucksystem / Print system | Apache-2.0 with CUPS exceptions |
| Pycairo | Testdaten / Test fixtures | LGPL-2.1 or MPL-1.1 |

GTK-Übersetzungen werden zur Laufzeit abgefragt, einschließlich verfügbarer Texte aus dem GTK-3-Katalog. Maßgeblich sind die Hinweise der jeweiligen Distribution unter `/usr/share/doc/<Paket>/copyright`, einschließlich Ausnahmen und abweichender Lizenzen einzelner Dateien.

GTK translations are looked up at runtime, including available strings from the GTK 3 catalog. Consult the distribution's `/usr/share/doc/<package>/copyright` files for exact terms, exceptions and individual file licenses.
