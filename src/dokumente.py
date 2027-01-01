"""Lokale Auswahl prüfen und PDF-Einträge ohne Archivpfade bereitstellen."""
from contextlib import contextmanager
from dataclasses import dataclass
import lzma
from pathlib import Path
import shutil
import stat
import tarfile
import tempfile
import zipfile
import zlib

from sprache import text as tr
from gi.repository import Gio, GLib


@dataclass(frozen=True)
class Dokument:
    pfad: Path
    titel: str
    herkunft: str = ""


def pruefen(pfad, titel, herkunft=""):
    with pfad.open("rb") as quelle:
        if b"%PDF-" not in quelle.read(1024):
            raise ValueError(tr(f"Kein PDF-Kopf gefunden in „{titel}“.", f"No PDF header found in “{titel}”."))
    return Dokument(pfad, titel, herkunft)


def entpacken(quelle, name, groesse, ziel, herkunft):
    # Keine Namen, Links, Rechte oder Verzeichnisse aus dem Archiv übernehmen.
    titel = name.replace("\\", "/").split("/")[-1]
    if groesse > shutil.disk_usage(ziel.parent).free:
        raise ValueError(tr(f"Zu wenig temporärer Speicher für „{titel}“.", f"Insufficient temporary storage for “{titel}”."))
    with ziel.open("xb") as ausgabe:
        shutil.copyfileobj(quelle, ausgabe)
    if ziel.stat().st_size != groesse:
        raise ValueError(tr(f"Unvollständiger Archiveintrag „{titel}“.", f"Incomplete archive entry “{titel}”."))
    return pruefen(ziel, titel, herkunft)


def archiv(pfad, ordner):
    eintragstext = tr("Eintrag", "entry")
    try:
        if pfad.suffix.lower() == ".zip" or zipfile.is_zipfile(pfad):
            with zipfile.ZipFile(pfad) as datei:
                for i, eintrag in enumerate(datei.infolist()):
                    typ = stat.S_IFMT(eintrag.external_attr >> 16)
                    if typ not in (0, stat.S_IFREG) or not eintrag.filename.lower().endswith(".pdf"):
                        continue
                    if eintrag.flag_bits & 1:
                        raise ValueError(tr("PDF-Eintrag ist passwortgeschützt.", "The PDF entry is password-protected."))
                    with datei.open(eintrag) as quelle:
                        yield entpacken(quelle, eintrag.filename, eintrag.file_size,
                                        ordner / f"{i}.pdf",
                                        f"{pfad}  ▸  {eintrag.filename}  ({eintragstext} {i + 1})")
        else:
            with tarfile.open(pfad, "r:*") as datei:
                for i, eintrag in enumerate(datei):
                    if eintrag.isfile() and eintrag.name.lower().endswith(".pdf"):
                        with datei.extractfile(eintrag) as quelle:
                            yield entpacken(quelle, eintrag.name, eintrag.size,
                                            ordner / f"{i}.pdf",
                                            f"{pfad}  ▸  {eintrag.name}  ({eintragstext} {i + 1})")
    except (zipfile.BadZipFile, tarfile.TarError, zlib.error, lzma.LZMAError,
            ValueError, RuntimeError, EOFError, OSError) as fehler:
        meldung = tr(
            f"„{pfad.name}“ konnte nicht gelesen werden. Bitte auf Beschädigung, "
            "Passwortschutz und unterstütztes Format (PDF, ZIP oder TAR) prüfen.",
            f"Cannot read “{pfad.name}”. Check for damage, password protection "
            "and a supported format (PDF, ZIP or TAR).")
        raise ValueError(f"{meldung}\n{fehler}") from fehler


@contextmanager
def auswahl(argumente, uris):
    # URI-Escaping erhält auch eingebettete Zeilenumbrüche im Dateinamen.
    if uris:
        namen = [Gio.File.new_for_uri(uri).get_path()
                 for uri in uris.split("\n") if uri]
    else:
        namen = argumente
    if not namen or not all(namen):
        raise ValueError(tr("Bitte lokale PDFs oder Archive auswählen.", "Please select local PDFs or archives."))
    dateien = []
    with tempfile.TemporaryDirectory(prefix="pdf-druck-") as tmp:
        for i, name in enumerate(namen):
            pfad = Path(name).absolute()
            if not pfad.is_file():
                raise ValueError(tr(f"Keine verfügbare Datei\n{pfad}", f"File unavailable\n{pfad}"))
            if pfad.suffix.lower() == ".pdf":
                dateien.append(pruefen(pfad, pfad.name))
            else:
                ordner = Path(tmp) / str(i)
                ordner.mkdir()
                dateien.extend(archiv(pfad, ordner))
        if not dateien:
            raise ValueError(tr("Keine PDF-Dateien in der Auswahl gefunden.", "No PDF files found in the selection."))
        yield sorted(dateien, key=lambda d: (
            GLib.utf8_collate_key_for_filename(d.titel.casefold(), -1), d.titel))
