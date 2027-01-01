"""wpprint – GTK-Druckdialog."""
from collections import Counter
from functools import lru_cache

from sprache import DE, text as tr
from gi.repository import GLib, GObject, Gtk, Pango


def elemente(widget):
    yield widget
    kind = widget.get_first_child()
    while kind:
        yield from elemente(kind)
        kind = kind.get_next_sibling()


@lru_cache(maxsize=512)
def deutsch(text):
    # Die GTK-4-Sprachdatei unter Ubuntu 24.04 enthält nur einen Teil
    # der Backend-Texte. GTK 3 liefert die fehlenden Kontexte mit.
    wort = text.removesuffix(":")
    if not wort.strip():
        return text
    for kontext in ("printing option value", "printing option", "printer option",
                    "printer option value",
                    "cover page", "paper size", None):
        wert = (GLib.dpgettext2("gtk30", kontext, wort) if kontext
                else GLib.dgettext("gtk30", wort))
        if wert != wort:
            return wert + text[len(wort):]
    # Tatsächliche Aufdrucke müssen erkennbar bleiben. Nur die Anzeige
    # erläutern, niemals IDs, PPD-Werte oder den gedruckten Text ändern.
    if text.endswith(" Italic"):
        return text.removesuffix(" Italic") + " kursiv"
    return {
        "Briefsumchlag": "Briefumschlag", "form": "Formular",
        "CONFIDENTIAL": "Vertraulich (CONFIDENTIAL)",
        "COPY": "Kopie (COPY)", "DO NOT PHOTOCOPY": "Nicht kopieren (DO NOT PHOTOCOPY)",
        "DRAFT": "Entwurf (DRAFT)", "FINAL": "Endfassung (FINAL)",
        "PROOF": "Korrekturabzug (PROOF)", "Solid-Schriftart": "Gefüllte Schrift",
    }.get(text, text)


def beschriftung(widget, *_):
    vorher = widget.get_text()
    nachher = deutsch(vorher)
    if vorher != nachher:
        widget.set_text(nachher)


def lokalisieren(notebook):
    if not DE:
        return False
    # GTK erzeugt die Optionen beim Druckerwechsel neu und verwendet
    # die Beschriftungen der Auswahllisten beim Scrollen mehrfach.
    for i in range(1, notebook.get_n_pages()):
        for widget in elemente(notebook.get_nth_page(i)):
            if isinstance(widget, Gtk.Label) and not getattr(widget, "_deutsch", False):
                widget._deutsch = True
                beschriftung(widget)
                widget.connect("notify::label", beschriftung)
    return False


def stapelvorschau(vorlage):
    """Zwei Beispielsätze mit den Blatt-Widgets des GTK-Druckdialogs."""
    breite, hoehe = vorlage.get_size_request()
    bild = Gtk.Fixed(accessible_role=Gtk.AccessibleRole.IMG)
    bild.update_property([Gtk.AccessibleProperty.LABEL],
                         [tr("Dokumente A, B, C – Dokumente A, B, C", "Documents A, B, C – Documents A, B, C")])
    # Wie im Original liegt das vordere Blatt links unten. Die drei
    # Blattkanten teilen sich den vertikalen Versatz der GTK-Vorschau.
    schritt = breite // 2 + 1
    satzbreite = breite + 2 * schritt
    for start in (0, satzbreite + 24):
        for i in (2, 1, 0):
            blatt = type(vorlage)(width_request=breite, height_request=hoehe)
            blatt.get_first_child().set_text("ABC"[i])
            bild.put(blatt, start + i * schritt, (2 - i) * schritt // 2)
    bild.put(Gtk.Label(label="–", width_request=24, height_request=hoehe + schritt),
             satzbreite, 0)
    return bild


class Stapeldialog:
    def __init__(self, dateien):
        self.dialog = Gtk.PrintUnixDialog.new(tr("PDF-Dateien drucken", "Print PDF Files"), None)
        self.dialog.set_embed_page_setup(True)
        self.dialog.set_manual_capabilities(Gtk.PrintCapabilities.GENERATE_PDF)
        self.dialog.set_default_size(940, 680)
        self.dialog.set_resizable(True)
        self.felder = {w.get_buildable_id(): w for w in elemente(self.dialog)
                       if w.get_buildable_id()}
        f = self.felder
        try:
            self.buch = f["notebook"]
            seite = f["general_main_box"]
            self.buch.set_tab_label_text(seite, tr("Dateiauswahl", "File Selection"))
            self.buch.set_current_page(0)
            self.buch.set_scrollable(True)
            f["printer_swin"].set_vexpand(False)
            f["printer_swin"].set_min_content_height(100)
            f["frame_template1"].hide()
            f["page_set_combo"].hide()
            f["label8"].hide()
            kopien = f["box3"]
            f["copies_spin"].set_value(1)
            # GTK steuert die Empfindlichkeit des Originalschalters selbst.
            # Die Hülle sperrt ihn unabhängig davon nur während der Stapelwahl.
            self.einzelsortierung = Gtk.Box()
            raster = f["grid1"]
            raster.remove(f["collate_check"])
            self.einzelsortierung.append(f["collate_check"])
            raster.attach(self.einzelsortierung, 0, 1, 1, 1)
            self.gesamtstapel = Gtk.CheckButton(label=tr("Gesamten Dateistapel zusammentragen", "Collate entire batch"))
            self.gesamtstapel.set_tooltip_text(
                tr("Alle ausgewählten Dateien der Reihe nach drucken, dann den Stapel wiederholen.", "Print all selected files in order, then repeat the batch."))
            raster.attach(self.gesamtstapel, 0, 3, 3, 1)
            # Nur die Originalvorschau bestimmt die Spaltenbreite. So bleibt
            # das Kopienfeld auch bei zwei Dreiergruppen unverändert.
            original = f["page_collate_preview"]
            raster.remove(original)
            self.vorschau = Gtk.Stack()
            self.vorschau.add_named(original, "seiten")
            rahmen = Gtk.Overlay()
            bild = stapelvorschau(f["page_a1"])
            bild.set_halign(Gtk.Align.START)
            rahmen.add_overlay(bild)
            self.vorschau.add_named(rahmen, "dokumente")
            raster.attach(self.vorschau, 1, 1, 1, 2)
            self.gesamtstapel.connect("toggled", self.vorschau_wechseln)
        except KeyError as fehler:
            self.dialog.destroy()
            raise RuntimeError(tr(f"GTK-Druckdialog nicht kompatibel. Element fehlt: {fehler}",
                                  f"Incompatible GTK print dialog. Missing element: {fehler}")) from fehler

        self.drucken = self.dialog.get_widget_for_response(Gtk.ResponseType.OK)
        self.dateien = dateien
        self.haken = []
        self.anzahl = len(dateien)
        self.zaehler = Gtk.Label(xalign=0, hexpand=True)
        self.zaehler.add_css_class("heading")
        leiste = Gtk.Box(spacing=8)
        leiste.append(self.zaehler)
        for text, aktiv in ((tr("Alle auswählen", "Select All"), True), (tr("Keine auswählen", "Select None"), False)):
            taste = Gtk.Button(label=text)
            taste.connect("clicked", self.alle, aktiv)
            leiste.append(taste)
        seite.append(leiste)
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4,
                        margin_top=6, margin_bottom=6, margin_start=8, margin_end=8)
        rollen = Gtk.ScrolledWindow(vexpand=True, has_frame=True)
        rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rollen.set_child(liste)
        seite.append(rollen)
        seite.reorder_child_after(kopien, rollen)
        namen = Counter(d.titel for d in dateien)
        for d in dateien:
            haken = Gtk.CheckButton(active=True, hexpand=True)
            inhalt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=6,
                             margin_top=3, margin_bottom=3)
            inhalt.append(self.zeile(d.titel))
            if namen[d.titel] > 1:
                quelle = self.zeile(d.herkunft or str(d.pfad))
                quelle.add_css_class("dim-label")
                quelle.add_css_class("caption")
                inhalt.append(quelle)
            haken.set_child(inhalt)
            haken.set_tooltip_text(d.herkunft or str(d.pfad))
            haken.connect("toggled", self.geaendert)
            liste.append(haken)
            self.haken.append(haken)
        self.sortierbindung = None
        self.treibersortierung = None
        self.gesamtstapel.connect("toggled", self.stapelwahl)
        f["copies_spin"].connect("value-changed", self.kopienwahl)
        self.dialog.connect("notify::selected-printer", self.druckerwechsel)
        self.drucken.connect("notify::sensitive", self.sperre)
        self.druckerwechsel()

    @staticmethod
    def zeile(text):
        return Gtk.Label(label=text, xalign=0, wrap=True,
                         wrap_mode=Pango.WrapMode.WORD_CHAR, hexpand=True)

    def druckerwechsel(self, *_):
        if self.sortierbindung:
            self.sortierbindung.unbind()
            self.sortierbindung = None
            self.treibersortierung = None
        GLib.idle_add(self.treiberoptionen)
        self.aktualisieren()

    def treiberoptionen(self):
        lokalisieren(self.buch)
        # Manche PPDs bieten zusätzlich zum GTK-Schalter dieselbe Funktion
        # unter „Sortieren“ an. Beide Werte erreichen den CUPS-Filter.
        if self.sortierbindung or not self.dialog.get_selected_printer():
            return False
        if self.dialog.get_settings().get("cups-Coll") in ("True", "False"):
            for w in elemente(self.buch):
                if isinstance(w, Gtk.CheckButton) and w.get_label() in ("Sortieren", "Collate"):
                    if w.get_sensitive():
                        self.treibersortierung = w
                        self.stapelwahl()
                    self.sortierbindung = w.bind_property(
                        "active", self.felder["collate_check"], "active",
                        GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE)
                    break
        return False

    def vorschau_wechseln(self, schalter):
        self.vorschau.set_visible_child_name(
            "dokumente" if schalter.get_active() else "seiten")

    def kopienwahl(self, *_):
        erlaubt = self.anzahl > 1 and self.felder["copies_spin"].get_value_as_int() > 1
        if not erlaubt:
            self.gesamtstapel.set_active(False)
        self.gesamtstapel.set_sensitive(erlaubt)

    def stapelwahl(self, *_):
        einzeln = not self.gesamtstapel.get_active()
        self.einzelsortierung.set_sensitive(einzeln)
        if self.treibersortierung is not None:
            self.treibersortierung.set_sensitive(einzeln)

    def bereit(self):
        p = self.dialog.get_selected_printer()
        return bool(self.anzahl and p and p.has_details() and p.is_accepting_jobs()
                    and p.accepts_pdf() and not p.is_virtual())

    def sperre(self, *_):
        # GTK setzt die Empfindlichkeit nach einem Druckerwechsel selbst.
        if self.drucken.get_sensitive() and not self.bereit():
            self.drucken.set_sensitive(False)

    def aktualisieren(self):
        self.kopienwahl()
        anzahl = len(self.haken)
        if anzahl == 1:
            muster = tr("{n} von 1 Datei ausgewählt", "{n} of 1 file selected")
        else:
            muster = tr("{n} von {gesamt} Dateien ausgewählt", "{n} of {gesamt} files selected")
        self.zaehler.set_text(muster.format(n=self.anzahl, gesamt=anzahl))
        self.drucken.set_sensitive(self.bereit())

    def geaendert(self, haken):
        self.anzahl += 1 if haken.get_active() else -1
        self.aktualisieren()

    def alle(self, taste, aktiv):
        for haken in self.haken:
            haken.set_active(aktiv)

    def auswahl(self):
        return [d for d, h in zip(self.dateien, self.haken) if h.get_active()]
