"""Integrationstest mit privatem IPP-Empfänger, ohne Systemwarteschlange."""
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from io import BytesIO
import socketserver
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

import cairo
import stapeldruck as app


def attribut(typ, name, wert):
    return (bytes([typ]) + struct.pack(">H", len(name)) + name
            + struct.pack(">H", len(wert)) + wert)


class Empfaenger(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.headers.get("Transfer-Encoding") == "chunked":
            daten = bytearray()
            while True:
                n = int(self.rfile.readline(), 16)
                daten.extend(self.rfile.read(n))
                self.rfile.readline()
                if not n:
                    break
        else:
            daten = self.rfile.read(int(self.headers["Content-Length"]))
        op = int.from_bytes(daten[2:4], "big")
        self.server.anfragen.append((op, daten))
        antwort = (daten[:2] + b"\0\0" + daten[4:8] + b"\x01"
                   + attribut(71, b"attributes-charset", b"utf-8")
                   + attribut(72, b"attributes-natural-language", b"en"))
        if op == 5:  # Create-Job
            nummer = struct.pack(">I", len(self.server.anfragen))
            antwort += b"\x02" + attribut(33, b"job-id", nummer)
        elif op == 0x4002:  # CUPS-Get-Printers
            antwort += (b"\x04" + attribut(66, b"printer-name", b"Test")
                        + attribut(69, b"printer-uri-supported", b"ipp://localhost/printers/Test"))
        self.send_response(200)
        self.send_header("Content-Type", "application/ipp")
        self.send_header("Content-Length", str(len(antwort) + 1))
        self.end_headers()
        self.wfile.write(antwort + b"\x03")


class TestIPP(unittest.TestCase):
    def test_uebergabe(self):
        self.uebergabe(True)

    def test_ohne_zusammentragen(self):
        self.uebergabe(False)

    def test_gesamten_dateistapel(self):
        self.uebergabe(False, durchlaeufe=2)

    def uebergabe(self, sortiert, durchlaeufe=1):
        with tempfile.TemporaryDirectory() as tmp:
            sock = tmp + "/ipp.sock"
            try:
                server = socketserver.ThreadingUnixStreamServer(sock, Empfaenger)
            except PermissionError:
                self.skipTest("Lokaler Unix-Socket gesperrt")
            server.daemon_threads = True
            server.anfragen = []
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            self.addCleanup(app.cups.setServer, app.cups.getServer())
            app.cups.setServer(sock)
            self.assertEqual(app.cups.getServer(), sock)
            pdf = Path(tmp) / "Ä 10.pdf"
            inhalte = {}
            for titel in ("Ä 2.pdf", "Ä 3.pdf", "Ä 10.pdf"):
                strom = BytesIO()
                seite = cairo.PDFSurface(strom, 100, 100)
                stift = cairo.Context(seite)
                stift.move_to(10, 50)
                stift.show_text(titel)
                seite.finish()
                inhalte[titel] = strom.getvalue()
            pdf.write_bytes(inhalte[pdf.name])
            archiv = pdf.with_suffix(".zip")
            with zipfile.ZipFile(archiv, "w") as z:
                z.writestr("innen/Ä 2.pdf", inhalte["Ä 2.pdf"])
                z.writestr("innen/Ä 3.pdf", inhalte["Ä 3.pdf"])
            optionen = {"Collate": str(sortiert), "Coll": str(sortiert),
                        "copies": "2", "ColorModel": "Gray", "Duplex": "DuplexNoTumble",
                        "PageSize": "A4", "InputSlot": "Internal", "Resolution": "600dpi"}
            with app.auswahl([pdf, archiv], None) as docs, patch.object(
                    app, "druckdialog", return_value=(docs if durchlaeufe > 1 else docs[::2], "Test", optionen, durchlaeufe)):
                self.assertEqual([d.titel for d in docs], ["Ä 2.pdf", "Ä 3.pdf", "Ä 10.pdf"])
                app.drucken(docs)
            jobs = [d for op, d in server.anfragen if op == 5]
            daten = [d for op, d in server.anfragen if op == 6]
            erwartet = ["Ä 2.pdf", "Ä 10.pdf"]
            kopien = 2
            if durchlaeufe == 2:
                erwartet = ["Ä 2.pdf", "Ä 3.pdf", "Ä 10.pdf"] * 2
                kopien = 1
            self.assertEqual(len(jobs), len(erwartet))
            self.assertEqual(len(daten), len(erwartet))
            # Der Empfänger verwendet die laufende IPP-Anfragenummer als Job-ID.
            ids = [nr for nr, (op, _) in enumerate(server.anfragen, 1) if op == 5]
            self.assertEqual(len(set(ids)), len(erwartet))
            for i, titel in enumerate(erwartet):
                self.assertIn(titel.encode(), jobs[i])
                self.assertIn(attribut(33, b"copies", struct.pack(">I", kopien)), jobs[i])
                for schalter in (b"Collate", b"Coll"):
                    self.assertIn(attribut(34, schalter, bytes([sortiert])), jobs[i])
                for key, value in optionen.items():
                    if key not in ("copies", "Collate", "Coll"):
                        self.assertIn(attribut(66, key.encode(), value.encode()), jobs[i])
                self.assertIn(attribut(33, b"job-id", struct.pack(">I", ids[i])), daten[i])
                self.assertTrue(daten[i].endswith(inhalte[titel]))
            self.assertFalse(docs[0].pfad.exists())
