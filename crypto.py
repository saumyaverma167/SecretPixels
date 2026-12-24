"""(2,2) visual cryptography with 2x2 pixel expansion."""
import os
import numpy as np
from PIL import Image, ImageChops, ImageOps

PATTERNS = np.array([[[1,1],[0,0]], [[0,0],[1,1]], [[1,0],[1,0]],
                     [[0,1],[0,1]], [[1,0],[0,1]], [[0,1],[1,0]]], dtype=np.uint8)
MAX_SIDE = 500

def random_index(shape):
    """Uniform values 0-5 from the operating system's secure random source."""
    size = shape[0] * shape[1]
    out = np.empty(0, np.uint8)
    while out.size < size:
        raw = np.frombuffer(os.urandom(size + 64), np.uint8)
        out = np.concatenate([out, raw[raw < 252] % 6])
    return out[:size].reshape(shape)

def split_channel(ink):
    """ink: 2D array, 1 = dark. Returns two shares (1 = dark)."""
    first = PATTERNS[random_index(ink.shape)]
    second = np.where(ink[:, :, None, None] == 1, 1 - first, first)
    h, w = ink.shape
    return [s.transpose(0, 2, 1, 3).reshape(h * 2, w * 2) for s in (first, second)]

def prepare(img):
    img = ImageOps.exif_transpose(img).convert("RGBA")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    white = Image.new("RGBA", img.size, "white")
    return Image.alpha_composite(white, img).convert("RGB")

def encrypt(img, colour=False):
    img = prepare(img)
    channels = img.split() if colour else [img.convert("L")]
    shares = [[], []]
    for channel in channels:
        ink = (np.array(channel.convert("1")) == 0).astype(np.uint8)  # dithered
        for i, s in enumerate(split_channel(ink)):
            shares[i].append(Image.fromarray(((1 - s) * 255).astype(np.uint8)))
    return [Image.merge("RGB", s) if colour else s[0].convert("RGB") for s in shares]

def stack(a, b):
    """Same effect as printing both shares on transparencies and overlaying them."""
    if a.size != b.size:
        raise ValueError("The two shares must be the same size.")
    return ImageChops.darker(a.convert("RGB"), b.convert("RGB"))
