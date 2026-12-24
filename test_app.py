import io, os, tempfile, unittest
import numpy as np
from PIL import Image
import app, crypto

class CryptoTest(unittest.TestCase):
    def test_stacking_and_secrecy(self):
        ink = np.array([[1, 0], [0, 1]], np.uint8)  # tiny test input
        a, b = crypto.split_channel(ink)
        dark = (a | b).reshape(2, 2, 2, 2).sum(axis=(1, 3))
        self.assertEqual(dark.tolist(), [[4, 2], [2, 4]])
        for s in (a, b):  # each share alone is always half dark
            self.assertTrue((s.reshape(2, 2, 2, 2).sum(axis=(1, 3)) == 2).all())

class FlowTest(unittest.TestCase):
    def setUp(self):
        app.DB = os.path.join(tempfile.mkdtemp(), "u.db")
        self.c = app.app.test_client()

    def post(self, url, **data):
        self.c.get(url)
        with self.c.session_transaction() as s:
            data["csrf"] = s["csrf"]
        return self.c.post(url, data=data)

    def test_full_flow(self):
        self.assertEqual(self.c.get("/").status_code, 302)
        who = dict(name="Tester", password="password-123")
        self.assertEqual(self.post("/signup", confirm="password-123", **who).status_code, 302)
        for mode in ("bw", "colour"):
            png = io.BytesIO()
            Image.new("RGBA", (20, 20), (200, 30, 30, 255)).save(png, "PNG")
            png.seek(0)
            r = self.post("/", action="encrypt", mode=mode, image=(png, "t.png"))
            self.assertIn(b"Stacked result", r.data)
        bad = self.post("/", action="encrypt", image=(io.BytesIO(b"x"), "x.png"))
        self.assertIn(b"not a supported image", bad.data)
        self.post("/logout")
        self.assertIn(b"Invalid username", self.post("/login", name="tester", password="wrong").data)
        self.assertEqual(self.post("/login", **who).status_code, 302)

if __name__ == "__main__":
    unittest.main()
