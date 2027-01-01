# wpprint 1.0.0

**PDF Batch Printing for Linux** · [Deutsch](README.de.md)

Select PDFs and archives in GNOME Files (Nautilus) and choose a printer and settings once for the entire batch. wpprint submits each PDF as a separate CUPS job, so each document starts on a fresh sheet even when printing double-sided.

![Nautilus shows “Print PDF Files” for a PDF, a ZIP archive and a TAR archive.](screenshots/wpprint_NautilusContextMenu_EN.png)

## Requirements

Tested on Ubuntu 24.04 and 26.04 with a graphical session, Nautilus and a configured CUPS queue that accepts PDFs. The DEB requires Python 3.9 or later, PyGObject, GTK 4, pycups, Nautilus 43 or later and python3-nautilus 4.0 or later. APT resolves the [package dependencies](debian/control). wpprint does not configure printers.

## Installation

Download `wpprint_1.0.0_all.deb` and `wpprint_1.0.0_all.deb.sha256` from the same release into one directory. Finish any file transfers, then run these commands in that directory.

```bash
sha256sum -c wpprint_1.0.0_all.deb.sha256 &&
sudo apt install ./wpprint_1.0.0_all.deb &&
nautilus -q
```

Reopen Files to load the extension.

## Printing

1. Select local PDFs, ZIP or TAR archives. Nautilus also recognizes `.tar.gz`, `.tgz`, `.tar.bz2`, `.tbz`, `.tbz2`, `.tar.xz` and `.txz`. Choose **Print PDF Files** from the context menu. You can also run `wpprint Report.pdf Attachments.zip` to open the same dialog.
2. Review the list. All PDFs start selected, including files in archive subdirectories. Natural sorting puts “Part 2” before “Part 10”. Check the source to distinguish identical names. Uncheck any files you want to skip.
3. Choose a printer, copy count and available options such as duplex. wpprint prints every page of each selected document. Cancelling the dialog submits no jobs.

![wpprint with seven PDFs selected in natural order and one copy.](screenshots/wpprint_MainWindow_EN.png)

### Two copies of A, B and C

| Setting | Order |
| --- | --- |
| Default, copies per file | A A B B C C |
| Collate entire batch | A B C A B C |

The second option becomes available with at least two selected files and two copies. It repeats the batch with one copy per job and disables collation within individual documents.

![The draft is unchecked. The preview shows two complete batches of six PDFs each.](screenshots/wpprint_CollateEntireBatch_EN.png)

The interface uses German for German language settings and English otherwise. System and driver labels depend on installed translations.

Nested archives are skipped. There is no password prompt. Use trusted archives and allow space for extracted PDFs. Temporary files are removed on completion or cancellation. If submission fails, wpprint stops. Check the queue before retrying as previously accepted jobs may still print.

## Build and test

In addition to the runtime dependencies, install the tools with `sudo apt install build-essential dpkg-dev debhelper python3-cairo`. From the extracted source directory, build the DEB and SHA256 file, verify both without installing, then run the ten regression tests. They use generated data and a local Unix socket. No printer is needed. The tests check error messages in German.

```bash
./bauen.sh
/usr/bin/python3 -B tests/paket.py
LANGUAGE=de PYTHONPATH=src /usr/bin/python3 -B -m unittest discover -s tests -v
```

## Uninstall

Close print dialogs and finish any file transfers. Reopen Files after running these commands.

```bash
sudo apt purge wpprint &&
nautilus -q
```

## Contact

Please use [GitHub Issues](https://github.com/Aetzer99/wpprint/issues) for questions, bug reports and suggestions. Issues are public. Remove personal information and confidential documents before posting.

## License

Copyright © 2027 Wolfgang Probst. [GNU GPL version 3](LICENSE) (GPL-3.0-only), without warranty. [Third-party notices](THIRD_PARTY.md).
