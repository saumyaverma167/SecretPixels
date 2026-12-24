# SecretPixels - Visual Cryptography System
Python, Flask, Pillow, NumPy. (2,2) scheme with 2x2 pixel expansion.

## Run (Windows)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python app.py          (open http://127.0.0.1:5000 and Sign up)
    python -m unittest

## Notes
Shares are twice the width and height of the processed image (input is limited to 500 px).
The result is halftoned and has lower contrast than the original. Keep shares as PNG and do not resize them.
Anyone holding both shares can read the secret, so send them through different channels.
