import base64, io, os, secrets, sqlite3
from flask import Flask, abort, redirect, render_template, request, session
from PIL import Image
from werkzeug.security import check_password_hash, generate_password_hash
import crypto

def secret_key():  # saved, so restarting does not break logins
    if not os.path.exists("secret.key"):
        with open("secret.key", "w") as f:
            f.write(secrets.token_hex(32))
    with open("secret.key") as f:
        return f.read()

app = Flask(__name__)
app.secret_key = secret_key()
app.config.update(MAX_CONTENT_LENGTH=10 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_NAME="secretpixels")
DB = "users.db"

def db(sql, args=()):
    con = sqlite3.connect(DB)
    with con:
        con.execute("CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, password TEXT)")
        rows = con.execute(sql, args).fetchall()
    con.close()
    return rows

@app.before_request
def csrf():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and not secrets.compare_digest(
            request.form.get("csrf", "").encode(), session["csrf"].encode()):
        return redirect(request.path)  # expired form: reload it

@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response

def account(signup):
    if "user" in session:
        return redirect("/")
    error, name = None, request.form.get("name", "").strip().lower()
    if request.method == "POST":
        pw = request.form.get("password", "")
        row = db("SELECT password FROM users WHERE name=?", (name,))
        if not signup:
            if not row or not check_password_hash(row[0][0], pw):
                error = "Invalid username or password."
        elif row:
            error = "That username is already taken."
        elif len(name) < 3 or len(pw) < 8:
            error = "Username needs 3+ characters and password 8+."
        elif pw != request.form.get("confirm"):
            error = "Passwords do not match."
        else:
            db("INSERT INTO users VALUES(?,?)", (name, generate_password_hash(pw)))
        if not error:
            session.clear()
            session["user"] = name
            return redirect("/")
    return render_template("auth.html", signup=signup, error=error, name=name)

@app.route("/login", methods=["GET", "POST"])
def login():
    return account(False)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    return account(True)

@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")

def data_uri(img):
    out = io.BytesIO()
    img.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()

def upload(field):
    f = request.files.get(field)
    if not f or not f.filename:
        raise ValueError("Choose an image first.")
    try:
        img = Image.open(f.stream)
        if img.width * img.height > 25_000_000:
            raise ValueError
        img.load()
        return img
    except Exception:
        raise ValueError("That file is not a supported image, or it is too large.")

@app.route("/", methods=["GET", "POST"])
def home():
    if "user" not in session:
        return redirect("/login")
    images, error = [], None
    if request.method == "POST":
        try:
            if request.form.get("action") == "encrypt":
                a, b = crypto.encrypt(upload("image"), request.form.get("mode") == "colour")
                images = [("Share 1", data_uri(a)), ("Share 2", data_uri(b)),
                          ("Stacked result", data_uri(crypto.stack(a, b)))]
            else:
                images = [("Recovered secret", data_uri(crypto.stack(upload("share1"), upload("share2"))))]
        except ValueError as e:
            error = str(e)
    return render_template("index.html", user=session["user"], images=images, error=error)

@app.errorhandler(413)
def too_large(_):
    return 'File is larger than 10 MB. <a href="/">Go back</a>', 413

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
