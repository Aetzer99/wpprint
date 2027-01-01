"""Nautilus 4 menu provider for local PDF batches."""
from gi.repository import Gio, GLib, GObject, Nautilus


class Wpprint(GObject.GObject, Nautilus.MenuProvider):
    def get_file_items(self, files):
        paths = []
        for item in files:
            path = item.get_location().get_path()
            if not path or item.is_directory() or not path.lower().endswith(
                    (".pdf", ".zip", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz",
                     ".tbz2", ".tar.xz", ".txz")):
                return []
            paths.append(path)
        if not paths:
            return []
        de = GLib.get_language_names()[0].split("_")[0].split(".")[0] == "de"
        action = Nautilus.MenuItem(
            name="Wpprint::print",
            label="PDF-Dateien drucken" if de else "Print PDF Files",
            tip="PDF-Stapeldruck für Linux" if de else "PDF Batch Printing for Linux",
            icon="printer-symbolic")
        action.connect("activate", self.print_files, paths)
        return [action]

    @staticmethod
    def print_files(action, paths):
        Gio.Subprocess.new(["/usr/bin/wpprint", *paths], Gio.SubprocessFlags.NONE)
