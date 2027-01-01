import io
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import stapeldruck as app
from dokumente import auswahl

PDF = b"%PDF-1.4\n%%EOF"


class TestDruck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pdf = self.root / "-Ä & # ' \n 10.pdf"
        self.pdf.write_bytes(PDF)
        self.zip = self.root / "Konto #1.ZIP"
        with zipfile.ZipFile(self.zip, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("a/../../-Ä & # ' \n 2.PDF", PDF + b"2")
            z.writestr("/absolut/abc.pdf", PDF + b"abc")
            z.writestr("ignorieren.txt", b"txt")
            link = zipfile.ZipInfo("Link.pdf")
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(link, "/etc/passwd")

    def test_mix(self):
        tar = self.root / "test.tar.gz"
        with tarfile.open(tar, "w:gz") as t:
            info = tarfile.TarInfo("pfad/abc.pdf")
            info.size = len(PDF)
            t.addfile(info, io.BytesIO(PDF))
        zip2 = self.root / "2.zip"
        with zipfile.ZipFile(zip2, "w") as z:
            z.writestr("innen/abc.pdf", PDF)
        files = [self.pdf, self.zip, tar, zip2]
        vorher = [p.read_bytes() for p in files]
        with auswahl([], "".join(p.as_uri()+"\n" for p in files)) as docs:
            self.assertEqual(len(docs), 5)
            quellen = [d.herkunft for d in docs if d.titel == "abc.pdf"]
            self.assertEqual(len(set(quellen)), 3)
            for quelle in (tar, zip2, self.zip):
                self.assertTrue(any(str(quelle) in q for q in quellen))
            self.assertEqual([d.titel for d in docs if d.titel.startswith("-")],
                             [self.pdf.name.replace("10.pdf", "2.PDF"), self.pdf.name])
            self.assertEqual(len({d.pfad for d in docs}), 5)
            for d in docs:
                if d.pfad != self.pdf:
                    tmp = d.pfad.parent.parent
                    self.assertTrue(d.pfad.stem.isdigit())
                    self.assertEqual(tmp.stat().st_mode & 0o777, 0o700)
                    self.assertTrue(d.pfad.read_bytes().startswith(PDF))
        self.assertFalse(tmp.exists())
        self.assertEqual(vorher, [p.read_bytes() for p in files])

    def test_archivfehler(self):
        ziel = self.root / "kaputt.zip"
        with zipfile.ZipFile(ziel, "w") as z:
            z.writestr("a.pdf", PDF)
        roh = ziel.read_bytes()
        pos = roh.index(b"PK\x01\x02") + 8
        for daten, meldung in [(roh[:10], "Beschädigung"),
                                (roh.replace(b"1.4", b"1.5"), "CRC"),
                                (roh[:pos]+b"\x01"+roh[pos+1:], "passwortgeschützt")]:
            ziel.write_bytes(daten)
            with self.assertRaisesRegex(ValueError, meldung), auswahl([self.zip, ziel], None):
                self.fail()

    def test_leer(self):
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("test.txt", PDF)
        with self.assertRaisesRegex(ValueError, "Keine PDF"), auswahl([self.zip], None):
            self.fail()

    @patch.object(app.cups, "Connection")
    @patch.object(app, "druckdialog", return_value=None)
    def test_abbruch(self, dialog, verbindung):
        with auswahl([self.zip], None) as docs:
            app.drucken(docs)
        dialog.assert_called_once_with(docs)
        self.assertEqual(len(docs), 2)
        verbindung.assert_not_called()
        self.assertFalse(docs[0].pfad.exists())

    @patch.object(app.cups, "Connection")
    @patch.object(app, "druckdialog", side_effect=lambda docs: (docs, "Test", {"copies": "2"}, 1))
    def test_fehler(self, dialog, verbindung):
        server = verbindung.return_value
        server.getPrinters.return_value = {"Test": {}}
        server.printFile.side_effect = [1, app.cups.IPPError(500, "Fehler")]
        with self.assertRaisesRegex(RuntimeError, "1 von 3"), auswahl([self.zip, self.pdf], None) as docs:
            app.drucken(docs)
        dialog.assert_called_once_with(docs)
        self.assertEqual(len(docs), 3)
        self.assertEqual(server.printFile.call_count, 2)
        self.assertTrue(all(not d.pfad.exists() for d in docs if d.pfad != self.pdf))

    @patch.object(app.cups, "Connection")
    @patch.object(app, "druckdialog", side_effect=lambda docs: (docs, "Test", {"copies": "2"}, 1))
    def test_stapel(self, dialog, verbindung):
        server = verbindung.return_value
        server.getPrinters.return_value = {"Test": {}}
        server.printFile.return_value = 10
        with zipfile.ZipFile(self.zip, "w") as z:
            for i in reversed(range(250)):
                z.writestr(f"Auszug {i}.pdf", PDF)
        with auswahl([self.zip], None) as docs:
            app.drucken(docs)
        dialog.assert_called_once_with(docs)
        self.assertEqual(len(docs), 250)
        self.assertEqual([c.args[2] for c in server.printFile.call_args_list],
                         [f"Auszug {i}.pdf" for i in range(250)])

    @patch.object(app.cups, "Connection")
    @patch.object(app, "druckdialog", side_effect=lambda docs: (docs, "Test", {"copies": "2"}, 2))
    def test_fehler_im_zweiten_satz(self, dialog, verbindung):
        server = verbindung.return_value
        server.getPrinters.return_value = {"Test": {}}
        server.printFile.side_effect = [1, 2, 3, app.cups.IPPError(500, "Fehler")]
        with self.assertRaisesRegex(RuntimeError, "3 von 6"), auswahl([self.zip, self.pdf], None) as docs:
            app.drucken(docs)
        aufrufe = server.printFile.call_args_list
        self.assertEqual(len(aufrufe), 4)
        self.assertEqual(aufrufe[0].args, aufrufe[3].args)
        self.assertTrue(all(c.args[3]["copies"] == "1" for c in aufrufe))
        self.assertTrue(all(not d.pfad.exists() for d in docs if d.pfad != self.pdf))
