#!/usr/bin/python3
"""wpprint 1.0.0"""
import sys

from sprache import initialisieren, text as tr

if __name__ == "__main__":
    initialisieren()

import cups
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk
from dokumente import auswahl
from dialog import Stapeldialog


def dialog_antwort(dialog):
    schleife = GLib.MainLoop()
    antwort = Gtk.ResponseType.CANCEL

    def fertig(widget, wert):
        nonlocal antwort
        antwort = wert
        schleife.quit()

    dialog.connect("response", fertig)
    dialog.present()
    schleife.run()
    return antwort


def druckoptionen(drucker, einstellungen, seite):
    # Das GTK-CUPS-Backend ergänzt u.a. PageSize, copies und OutputOrder.
    # Dieser lokale Entwurf wird niemals mit send() verschickt.
    alle = einstellungen.copy()
    alle.set_print_pages(Gtk.PrintPages.ALL)
    alle.set_page_set(Gtk.PageSet.ALL)
    for key in ("page-ranges", "cups-page-ranges", "cups-page-set"):
        alle.unset(key)
    entwurf = Gtk.PrintJob.new("PDF", drucker, alle, seite)
    optionen = {}

    def sammeln(key, value):
        if key.startswith("cups-") and value != "gtk-ignore-value":
            optionen[key[5:]] = value

    entwurf.get_settings().foreach(sammeln)
    ausrichtung = seite.get_orientation()
    if ausrichtung != Gtk.PageOrientation.PORTRAIT:
        optionen["orientation-requested"] = {
            Gtk.PageOrientation.LANDSCAPE: "4",
            Gtk.PageOrientation.REVERSE_LANDSCAPE: "5",
            Gtk.PageOrientation.REVERSE_PORTRAIT: "6",
        }[ausrichtung]
    return optionen


def druckdialog(dateien):
    stapel = Stapeldialog(dateien)
    dialog = stapel.dialog
    try:
        if dialog_antwort(dialog) != Gtk.ResponseType.OK:
            return None
        markiert = stapel.auswahl()
        if not markiert:
            return None
        drucker = dialog.get_selected_printer()
        if not drucker or drucker.is_virtual() or not drucker.accepts_pdf():
            raise ValueError(tr("Bitte einen CUPS-Drucker mit PDF-Unterstützung wählen.", "Please choose a CUPS printer that supports PDF."))
        optionen = druckoptionen(drucker, dialog.get_settings(), dialog.get_page_setup())
        durchlaeufe = 1
        if stapel.gesamtstapel.get_active() and len(markiert) > 1:
            durchlaeufe = stapel.felder["copies_spin"].get_value_as_int()
        return markiert, drucker.get_name(), optionen, durchlaeufe
    finally:
        dialog.destroy()


def drucken(dateien):
    wahl = druckdialog(dateien)
    if wahl is None:
        return
    dateien, name, optionen, durchlaeufe = wahl
    if durchlaeufe > 1:
        optionen = dict(optionen, copies="1")
    server = cups.Connection()
    if name not in server.getPrinters():
        raise ValueError(tr(f"Drucker {name} ist in CUPS nicht verfügbar.", f"Printer {name} is unavailable in CUPS."))
    gesamt = len(dateien) * durchlaeufe
    auftraege = (d for _ in range(durchlaeufe) for d in dateien)
    for index, dokument in enumerate(auftraege):
        try:
            nummer = server.printFile(name, str(dokument.pfad), dokument.titel, optionen)
            if nummer <= 0:
                raise RuntimeError(tr("CUPS hat keine Auftragsnummer zurückgegeben.", "CUPS did not return a job ID."))
        except (cups.IPPError, cups.HTTPError, RuntimeError, OSError, ValueError) as fehler:
            raise RuntimeError(tr(
                f"Übergabe an {name} fehlgeschlagen\n{dokument.titel}\n{fehler}\n\n"
                f"{index} von {gesamt} Aufträgen bestätigt. "
                "Weitere Dateien wurden nicht gesendet. "
                "Bitte vor erneutem Drucken die Warteschlange prüfen.",
                f"Submission to {name} failed\n{dokument.titel}\n{fehler}\n\n"
                f"{index} of {gesamt} jobs confirmed. No further files were sent. "
                "Check the queue before printing again."
            )) from fehler


def main():
    if Gtk.Settings.get_default() is None:
        sys.exit(tr("Keine grafische Sitzung für den Druckdialog verfügbar.", "No graphical session available for the print dialog."))
    Gtk.Settings.get_default().set_property("gtk-print-backends", "cups")
    try:
        with auswahl(sys.argv[1:], None) as dateien:
            drucken(dateien)
    except (ValueError, RuntimeError, OSError, GLib.Error, cups.IPPError, cups.HTTPError) as fehler:
        dialog = Gtk.MessageDialog(
            message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
            text=tr("PDF-Stapeldruck nicht abgeschlossen", "PDF batch printing did not complete"), secondary_text=str(fehler))
        dialog_antwort(dialog)
        dialog.destroy()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
