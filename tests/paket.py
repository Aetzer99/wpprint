"""Vergleiche das gebaute DEB mit den vorgesehenen Quellen, ohne Installation."""
import hashlib
from pathlib import Path
import subprocess
import tarfile
import io

basis = Path(__file__).resolve().parents[1]
paket = basis / "wpprint_1.0.0_all.deb"
digest = hashlib.sha256(paket.read_bytes()).hexdigest()
assert paket.with_suffix(".deb.sha256").read_text() == f"{digest}  {paket.name}\n"
dateien = {"usr/bin/wpprint": "wpprint",
           "usr/share/nautilus-python/extensions/wpprint.py": "nautilus/wpprint.py",
           "usr/share/doc/wpprint/copyright": "debian/copyright"}
for name in ("stapeldruck", "dialog", "dokumente", "sprache"):
    dateien[f"usr/share/wpprint/{name}.py"] = f"src/{name}.py"

for option, erwartet in [
        ("--ctrl-tarfile", {"control", "md5sums"}),
        ("--fsys-tarfile", set(dateien) | {"usr/share/man/man1/wpprint.1.gz",
                                          "usr/share/doc/wpprint/changelog.gz"})]:
    daten = subprocess.check_output(["dpkg-deb", option, paket])
    gefunden = set()
    with tarfile.open(fileobj=io.BytesIO(daten)) as archiv:
        for eintrag in archiv:
            assert eintrag.uid == eintrag.gid == 0
            name = eintrag.name.removeprefix("./")
            if eintrag.isdir():
                assert eintrag.mode == 0o755
                continue
            assert eintrag.isfile() and name not in gefunden
            gefunden.add(name)
            assert eintrag.mode == (0o755 if name == "usr/bin/wpprint" else 0o644)
            if name in dateien:
                assert archiv.extractfile(eintrag).read() == (basis / dateien[name]).read_bytes()
    assert gefunden == erwartet, gefunden ^ erwartet
print("Paketinhalt und SHA256 geprüft", digest)
