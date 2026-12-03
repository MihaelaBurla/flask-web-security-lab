from logging_config import configure_logging
from flask import Flask, render_template, request, session, redirect, url_for, make_response
from database import init_db
import sqlite3
from datetime import datetime
import os
import re
import uuid
from urllib.parse import urlparse
from werkzeug.utils import secure_filename
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_oidc import OpenIDConnect

app = Flask(__name__)

app.config.update({
    "SECRET_KEY": "cheie_secreta_laborator_08",
    "TESTING": True,
    "DEBUG": True,
    "OIDC_CLIENT_SECRETS": "client_secrets.json",
    "OIDC_USER_INFO_ENABLED": True,
    "OIDC_SCOPES": "openid email profile",
    "OIDC_INTROSPECTION_AUTH_METHOD": "client_secret_post",
    "OIDC_ID_TOKEN_COOKIE_SECURE": False
})

oidc = OpenIDConnect(app)

configure_logging(app)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[]
)

UPLOAD_FOLDER = "uploads/profile_images"
MAX_FILE_SIZE = 2 * 1024 * 1024
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

MOD_SECURIZAT = os.environ.get("MOD_SECURIZAT", "0") == "1"

if MOD_SECURIZAT:
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=True,
        PERMANENT_SESSION_LIFETIME=1800
    )

def get_utilizator_curent():
    username = session.get("username")

    if not username:
        return None

    connection = sqlite3.connect("users.db")
    connection.row_factory = sqlite3.Row

    utilizator = connection.execute(
        """
        SELECT id, username, email, nume, prenume,
               nume_afisat, site_url, tip
        FROM utilizatori
        WHERE username = ?
        """,
        (username,)
    ).fetchone()

    connection.close()
    return utilizator


init_db()


def validate_form(data):
    errors = []

    username = data.get("username", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")
    confirm_password = data.get("confirm_password", "")
    nume = data.get("nume", "").strip()
    prenume = data.get("prenume", "").strip()
    nume_afisat = data.get("nume_afisat", "").strip()
    site_url = data.get("site_url", "").strip()

    if not 3 <= len(username) <= 200:
        errors.append("Numele de utilizator trebuie să aibă între 3 și 200 de caractere.")

    if not 5 <= len(email) <= 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        errors.append("Adresa de email nu este validă.")

    if not 8 <= len(password) <= 64:
        errors.append("Parola trebuie să aibă între 8 și 64 de caractere.")

    if password != confirm_password:
        errors.append("Parolele nu coincid.")

    name_pattern = r"[A-Za-zĂÂÎȘȚăâîșț ]+"

    if not 2 <= len(nume) <= 50 or not re.fullmatch(name_pattern, nume):
        errors.append("Numele trebuie să conțină 2–50 de litere sau spații.")

    if not 2 <= len(prenume) <= 50 or not re.fullmatch(name_pattern, prenume):
        errors.append("Prenumele trebuie să conțină 2–50 de litere sau spații.")

    if not 2 <= len(nume_afisat) <= 100:
        errors.append("Numele afișat trebuie să aibă între 2 și 100 de caractere.")

    parsed_url = urlparse(site_url)
    if (
        not 10 <= len(site_url) <= 2048
        or parsed_url.scheme not in ("http", "https")
        or not parsed_url.netloc
    ):
        errors.append("Introdu o adresă URL validă, începând cu http:// sau https://.")

    return errors


@app.route("/")
def home():
    connection = sqlite3.connect("users.db")
    connection.row_factory = sqlite3.Row

    utilizatori = connection.execute(
        "SELECT username FROM utilizatori"
    ).fetchall()

    connection.close()

    return render_template(
        "register.html",
        utilizatori=utilizatori
    )

@app.route("/cauta")
def cauta_utilizator():
    nume = request.args.get("nume", "")

    connection = sqlite3.connect("users.db")
    connection.row_factory = sqlite3.Row

    utilizatori = connection.execute(
        f"SELECT id, username, email, nume, prenume, nume_afisat "
        f"FROM utilizatori WHERE nume = '{nume}'"
    ).fetchall()

    connection.close()

    return render_template(
        "search_results.html",
        utilizatori=utilizatori,
        nume=nume
    )


@app.route("/register", methods=["POST"])
@limiter.limit("5 per 15 minutes")

def register():
    errors = validate_form(request.form)

    if errors:
        return (
            "<h2>Date invalide</h2><ul>"
            + "".join(f"<li>{error}</li>" for error in errors)
            + '</ul><p><a href="/">Înapoi la formular</a></p>',
            400,
        )

    username = request.form["username"].strip()
    email = request.form["email"].strip()
    password = request.form["password"]
    nume = request.form["nume"].strip()
    prenume = request.form["prenume"].strip()
    nume_afisat = request.form["nume_afisat"].strip()
    site_url = request.form["site_url"].strip()

    image = request.files.get("imagine")
    image_path = None
    saved_image_path = None

    if image and image.filename:
        extension = os.path.splitext(secure_filename(image.filename))[1].lower()

        if extension not in ALLOWED_EXTENSIONS:
            return "Format invalid. Sunt acceptate doar JPG și PNG.", 400

        filename = str(uuid.uuid4()) + extension
        saved_image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        image.save(saved_image_path)
        image_path = saved_image_path

    connection = sqlite3.connect("users.db", timeout=5)

    try:
        connection.execute("""
            INSERT INTO utilizatori (
                username, email, password, nume, prenume,
                nume_afisat, site_url, timp_inregistrare,
                cale_imagine_profil
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            username, email, password, nume, prenume,
            nume_afisat, site_url, datetime.now().isoformat(),
            image_path
        ))
        connection.commit()

    except sqlite3.IntegrityError:
        connection.rollback()

        if saved_image_path and os.path.exists(saved_image_path):
            os.remove(saved_image_path)

        return (
            "Numele de utilizator sau adresa de email există deja. "
            '<a href="/">Înapoi la formular</a>',
            409,
        )

    finally:
        connection.close()

    return "Utilizatorul a fost înregistrat cu succes!"


@app.errorhandler(413)
def file_too_large(error):
    return "Fișierul încărcat depășește limita de 2 MB.", 413


@app.errorhandler(500)
def internal_server_error(error):
    app.logger.exception("Internal server error")
    return "Internal server error", 500

@app.route("/xss-test")
def xss_test():
    return render_template("xss_test.html")

@app.route("/autentificare", methods=["GET"])
def login():
    mesaj = request.cookies.get("mesajEroare")
    return render_template("login_form.html", mesaj=mesaj)

@app.route("/verificare", methods=["POST"])
def verificare():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    connection = sqlite3.connect("users.db")
    connection.row_factory = sqlite3.Row

    utilizator = connection.execute(
        "SELECT username, password FROM utilizatori WHERE username = ?",
        (username,)
    ).fetchone()

    connection.close()

    if utilizator and utilizator["password"] == password:
        session["username"] = utilizator["username"]
        session.permanent = True
        return redirect(url_for("contulmeu"))

    response = make_response(redirect(url_for("login")))
    response.set_cookie(
        "mesajEroare",
        "Utilizator și/sau parolă invalide?"
    )
    return response

@app.route("/contulmeu")
def contulmeu():
    if "username" not in session:
        return redirect(url_for("login"))

    return render_template(
        "contulmeu.html",
        username=session["username"]
    )

@app.route("/profil")
def profil():
    utilizator = get_utilizator_curent()

    if MOD_SECURIZAT and utilizator is None:
        return redirect(url_for("login"))

    if utilizator is None:
        utilizator = {
            "nume_afisat": "",
            "email": "",
            "site_url": ""
        }

    return render_template(
        "profil.html",
        utilizator=utilizator
    )

@app.route("/profil/actualizare", methods=["POST"])
def actualizare_profil():
    utilizator = get_utilizator_curent()

    if utilizator is None:
        if MOD_SECURIZAT:
            return redirect(url_for("login"))
        return "Nu există un utilizator autentificat pentru actualizare.", 400

    nume_afisat = request.form.get("nume_afisat", "").strip()
    email = request.form.get("email", "").strip()
    site_url = request.form.get("site_url", "").strip()

    if not nume_afisat or not email:
        return "Numele afișat și emailul sunt obligatorii.", 400

    connection = sqlite3.connect("users.db")
    connection.execute(
        """
        UPDATE utilizatori
        SET nume_afisat = ?, email = ?, site_url = ?
        WHERE id = ?
        """,
        (nume_afisat, email, site_url, utilizator["id"])
    )
    connection.commit()
    connection.close()

    return redirect(url_for("profil"))

@app.route("/admin")
def admin():
    utilizator_curent = get_utilizator_curent()

    if MOD_SECURIZAT:
        if utilizator_curent is None:
            return redirect(url_for("login"))

        if utilizator_curent["tip"] != "administrator":
            return "403 Forbidden", 403

    connection = sqlite3.connect("users.db")
    connection.row_factory = sqlite3.Row

    utilizatori = connection.execute(
        """
        SELECT id, username, email, nume, prenume,
               nume_afisat, site_url, tip
        FROM utilizatori
        """
    ).fetchall()

    connection.close()

    return render_template(
        "admin.html",
        utilizatori=utilizatori
    )

@app.route("/iesire")
def logout():
    utilizator = get_utilizator_curent()

    if MOD_SECURIZAT and utilizator is None:
        return redirect(url_for("login"))

    session.clear()
    return redirect(url_for("home"))

@app.route("/private")
@oidc.require_login
def private_area():
    """Example of a protected endpoint."""
    profile = session.get("oidc_auth_profile", {})
    print(profile)

    username = profile.get("preferred_username")
    email = profile.get("email")
    user_id = profile.get("sub")

    # Access token-ul JWT emis de Keycloak
    access_token = oidc.get_access_token()
    print("access_token=<%s>" % access_token)

    return ("""Hello %s, your email is %s and your user_id is %s!
    <ul>
      <li><a href="/">Home</a></li>
      <li><a href="http://localhost:8080/realms/swrealm/account">Account</a></li>
    </ul>""" % (username, email, user_id))

if __name__ == "__main__":
    app.run(port=4567, debug=True, ssl_context=("cert.pem", "key.pem"))