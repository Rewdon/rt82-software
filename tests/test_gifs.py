import shutil
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from rt82 import gifs
from rt82.app import App
from rt82.demo import FakeDevice
from rt82.keyboard import Keyboard


def make_gif(path, color="red", size=(480, 480), count=3):
    images = [Image.new("RGB", size, color) for _ in range(count)]
    for step, image in enumerate(images):
        image.putpixel((step, 0), (255, 255, 255))  # klatki musza sie roznic
    images[0].save(path, save_all=True, append_images=images[1:], duration=90, loop=0)
    return path


class TemporaryFolder(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        (self.folder / "zrodlo").mkdir()
        self.source = make_gif(self.folder / "zrodlo" / "kot.gif")


class LibraryTest(TemporaryFolder):
    def setUp(self):
        super().setUp()
        self.library = gifs.Library(self.folder / "gify")

    def test_add_copies_file_and_keeps_original(self):
        name = self.library.add(self.source)
        self.assertEqual(self.library.path(name).read_bytes(), self.source.read_bytes())
        self.assertTrue(self.source.exists())

    def test_same_name_never_overwrites(self):
        first = self.library.add(self.source)
        original = self.library.path(first).read_bytes()
        self.assertEqual(self.library.add(self.source), first)  # identyczny: bez kopii
        make_gif(self.source, color="blue")
        second = self.library.add(self.source)
        self.assertEqual(second, "kot (2).gif")
        self.assertEqual(self.library.path(first).read_bytes(), original)

    def test_rejects_broken_and_unknown_files(self):
        broken = self.folder / "zrodlo" / "zly.gif"
        broken.write_bytes(b"GIF89a to nie obrazek")
        for path in (broken, self.folder / "zrodlo" / "notatka.txt"):
            with self.assertRaises(gifs.GifError):
                self.library.add(path)
        self.assertEqual(self.library.names(), [])

    def test_disguised_postscript_never_reaches_ghostscript(self):
        disguised = self.folder / "zrodlo" / "obrazek.gif"
        disguised.write_bytes(b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 10 10\n%%EndComments\nshowpage\n%%EOF\n")
        with mock.patch("PIL.EpsImagePlugin.Ghostscript") as ghostscript:
            with self.assertRaises(gifs.GifError):
                self.library.add(disguised)
            self.library.folder.mkdir(exist_ok=True)
            shutil.copy(disguised, self.library.path("obrazek.gif"))  # plik wrzucony recznie do folderu
            for read in (lambda: gifs.frames(self.library.path("obrazek.gif")),
                         lambda: self.library.describe("obrazek.gif")):
                with self.assertRaises(OSError):
                    read()
        ghostscript.assert_not_called()

    def test_frames_are_fitted_to_screen(self):
        whole = gifs.frames(self.source)
        self.assertEqual((len(whole), whole[0][0].size, whole[0][1]), (3, (240, 135), 90))
        self.assertEqual(whole[0][0].getpixel((5, 60)), (0, 0, 0))  # czarny pas
        self.assertEqual(gifs.frames(self.source, fill=True)[0][0].getpixel((5, 60)), (255, 0, 0))

    def test_sets_survive_restart(self):
        slots = [{"file": "kot.gif", "fill": True}, None, None]
        self.library.save_set("praca", slots)
        self.library.save_set("dom", [None, slots[0], None])
        again = gifs.Library(self.library.folder)
        self.assertEqual(again.sets()["praca"], slots)
        self.assertEqual(sorted(again.sets()), ["dom", "praca"])

    def test_broken_sets_file_is_not_overwritten(self):
        self.library.folder.mkdir()
        self.library.sets_file.write_text("{zepsute", encoding="utf-8")
        with self.assertRaises(gifs.GifError):
            self.library.save_set("nowy", [None] * 3)
        self.assertEqual(self.library.sets_file.read_text(encoding="utf-8"), "{zepsute")


class GifTabTest(TemporaryFolder):
    def setUp(self):
        super().setUp()
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.device = FakeDevice()
        app = App(self.root, open_keyboard=lambda: Keyboard(self.device), backup_file=None,
                  gif_dir=self.folder / "gify")
        self.tab = app.gif_tab

    def test_add_put_save_and_return_to_set(self):
        self.tab.add([str(self.source)])
        self.assertEqual(self.tab.selected(), "kot.gif")
        self.assertEqual(len(self.tab.player.pictures), 3)
        self.tab.put(1)
        self.tab.set_name.set("praca")
        self.tab.save_set()
        self.tab.empty(1)
        self.assertEqual(self.tab.slot_names[1].get(), "— puste —")
        self.tab.set_name.set("praca")
        self.tab.load_set()
        self.assertEqual(self.tab.slot_names[1].get(), "kot.gif")

    def test_overwriting_set_asks_first(self):
        self.tab.add([str(self.source)])
        self.tab.put(0)
        self.tab.set_name.set("praca")
        self.tab.save_set()
        self.tab.put(2)
        with mock.patch("tkinter.messagebox.askyesno", return_value=False):
            self.tab.save_set()
        self.assertIsNone(self.tab.library.sets()["praca"][2])


if __name__ == "__main__":
    unittest.main()
