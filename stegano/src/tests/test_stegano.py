"""Tests automatiques : python -m unittest discover -s src/tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from PIL import Image  # noqa: E402

from steglsb import image, stego  # noqa: E402
from steglsb.cli import main  # noqa: E402
from steglsb.errors import (  # noqa: E402
    CapacityError,
    NoMessageError,
    PasswordRequiredError,
    WrongPasswordError,
)


def _noise(mode, size, seed=0):
    import random

    rnd = random.Random(seed)
    bands = len(mode) if mode in ("RGB", "RGBA") else 1
    raw = bytes(rnd.randrange(256) for _ in range(size[0] * size[1] * bands))
    return Image.frombytes(mode if bands > 1 else "L", size, raw)


class StegoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _path(self, name):
        return os.path.join(self.dir, name)

    def _roundtrip(self, img, secret, password=None):
        src, dst = self._path("in.png"), self._path("out.png")
        img.save(src)
        carrier = image.load(src)
        stego.hide(carrier, secret, password)
        image.save(carrier, dst)
        Image.open(dst).verify()  # l'image de sortie reste un PNG valide
        return stego.reveal(image.load(dst), password)

    def test_roundtrip_ascii(self):
        self.assertEqual(self._roundtrip(_noise("RGB", (50, 50)), "hello world"), "hello world")

    def test_roundtrip_unicode(self):
        secret = "Clé secrète : Chicoutimi ❄️ 🇨🇦 « ok »"
        self.assertEqual(self._roundtrip(_noise("RGB", (60, 60)), secret), secret)

    def test_empty_secret(self):
        self.assertEqual(self._roundtrip(_noise("RGB", (10, 10)), ""), "")

    def test_rgba_alpha_untouched(self):
        img = _noise("RGBA", (40, 40), seed=1)
        out = self._path("out.png")
        self._roundtrip(img, "transparent")
        alpha_in = img.getchannel("A").tobytes()
        alpha_out = Image.open(out).getchannel("A").tobytes()
        self.assertEqual(alpha_in, alpha_out)

    def test_palette_and_grayscale(self):
        self.assertEqual(self._roundtrip(_noise("RGB", (40, 40)).convert("P"), "palette"), "palette")
        self.assertEqual(self._roundtrip(_noise("L", (40, 40)), "gris"), "gris")

    def test_exact_capacity(self):
        img = _noise("RGB", (20, 20))           # 1200 bits = 150 octets
        img.save(self._path("in.png"))
        carrier = image.load(self._path("in.png"))
        limit = stego.capacity(carrier)
        self.assertEqual(limit, 150 - stego.HEADER_SIZE)
        stego.hide(carrier, "a" * limit)
        with self.assertRaises(CapacityError):
            stego.hide(image.load(self._path("in.png")), "a" * (limit + 1))

    def test_lsb_only_changes(self):
        img = _noise("RGB", (30, 30))
        img.save(self._path("in.png"))
        before = image.load(self._path("in.png")).data
        carrier = image.load(self._path("in.png"))
        stego.hide(carrier, "x" * 100)
        for a, b in zip(before, carrier.data):
            self.assertLessEqual(abs(a - b), 1)

    def test_no_message(self):
        _noise("RGB", (30, 30)).save(self._path("clean.png"))
        with self.assertRaises(NoMessageError):
            stego.reveal(image.load(self._path("clean.png")))

    def test_encrypted(self):
        secret = "mot de passe ✔"
        self.assertEqual(self._roundtrip(_noise("RGB", (60, 60)), secret, "hunter2"), secret)
        out = image.load(self._path("out.png"))
        with self.assertRaises(PasswordRequiredError):
            stego.reveal(out)
        with self.assertRaises(WrongPasswordError):
            stego.reveal(out, "mauvais")

    def test_cli_messages(self):
        tiny, big, out = self._path("tiny.png"), self._path("big.png"), self._path("o.png")
        _noise("RGB", (4, 4)).save(tiny)
        _noise("RGB", (40, 40)).save(big)
        self.assertEqual(main(["hide", "-i", tiny, "-o", out, "-s", "trop long pour 4x4"]), 1)
        self.assertEqual(main(["hide", "-i", big, "-o", out, "-s", "ok"]), 0)
        self.assertEqual(main(["reveal", out]), 0)
        self.assertEqual(main(["hide", "-i", big, "-o", self._path("x.jpg"), "-s", "ok"]), 1)
        self.assertEqual(main(["reveal", self._path("absent.png")]), 1)


if __name__ == "__main__":
    unittest.main()
