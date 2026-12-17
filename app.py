import os
import re
import secrets
import sqlite3
import math
from functools import wraps
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash

from disease_info import DISEASES, disease_details, disease_from_class
from predict import PredictionError, predict_image, prepare_image


BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("PLANT_SECRET_KEY") or secrets.token_hex(32),
    DATABASE=os.environ.get("PLANT_DISEASE_DB", str(BASE_DIR / "plant_disease.db")),
    UPLOAD_FOLDER=str(BASE_DIR / "static" / "uploads"),
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() == "true",
)
Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
(BASE_DIR / "dataset").mkdir(exist_ok=True)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA busy_timeout = 5000")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    database_path = Path(app.config["DATABASE"])
    database_path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(database_path)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            image_path TEXT NOT NULL,
            plant_name TEXT NOT NULL,
            disease_name TEXT NOT NULL,
            confidence REAL NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
            is_healthy INTEGER NOT NULL CHECK (is_healthy IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_predictions_user_created
            ON predictions(user_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_predictions_disease
            ON predictions(disease_name);
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    existing_admin = db.execute(
        "SELECT id FROM users WHERE role = 'admin' LIMIT 1"
    ).fetchone()
    generated_password = None
    if existing_admin is None:
        generated_password = os.environ.get("PLANT_ADMIN_PASSWORD") or "admin123"
        db.execute(
            """INSERT INTO users (name, email, username, password_hash, role)
               VALUES (?, ?, ?, ?, 'admin')""",
            (
                "Project Administrator",
                os.environ.get("PLANT_ADMIN_EMAIL", "admin@plant.local"),
                os.environ.get("PLANT_ADMIN_USERNAME", "admin"),
                generate_password_hash(generated_password),
            ),
        )
    db.commit()
    db.close()
    if generated_password:
        print(
            "Initial admin account created. Username: "
            f"{os.environ.get('PLANT_ADMIN_USERNAME', 'admin')} | "
            f"Password: {generated_password}"
        )
        if not os.environ.get("PLANT_ADMIN_PASSWORD"):
            print("Save this generated password; it is not shown again.")


init_db()


@app.before_request
def csrf_protect():
    if app.config.get("TESTING"):
        return
    if request.method == "POST":
        supplied = request.form.get("csrf_token", "")
        expected = session.get("_csrf_token", "")
        if not expected or not secrets.compare_digest(supplied, expected):
            abort(400, description="The form expired. Reload the page and try again.")


@app.context_processor
def inject_template_values():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_urlsafe(32)
    dataset_images = 0
    dataset_class_counts = {}
    image_extensions = {".jpg", ".jpeg", ".png"}
    dataset_dir = BASE_DIR / "dataset"
    if dataset_dir.is_dir():
        for path in dataset_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in image_extensions:
                dataset_images += 1
                cls_name = path.parent.name
                dataset_class_counts[cls_name] = dataset_class_counts.get(cls_name, 0) + 1

    return {
        "current_user": session.get("user"),
        "csrf_token": session["_csrf_token"],
        "has_model": (
            (BASE_DIR / "model" / "plant_disease_model.keras").is_file()
            and (BASE_DIR / "model" / "class_names.json").is_file()
        ),
        "dataset_images": dataset_images,
        "dataset_class_counts": dataset_class_counts,
        "dataset_ready": dataset_images >= 4 and len(dataset_class_counts) >= 2,
    }


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            flash("Please log in with an administrator account.", "warning")
            return redirect(url_for("admin_login", next=request.path))
        if session["user"].get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def authenticate(username, password, required_role=None):
    login_value = username.strip()
    row = get_db().execute(
        """SELECT * FROM users
           WHERE username = ? COLLATE NOCASE
              OR email = ? COLLATE NOCASE
           LIMIT 1""",
        (login_value, login_value.lower()),
    ).fetchone()
    if row is None or not check_password_hash(row["password_hash"], password):
        return None
    if required_role and row["role"] != required_role:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "username": row["username"],
        "email": row["email"],
        "role": row["role"],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not name or len(name) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid name and email address.", "danger")
        elif not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", username):
            flash("Username must be 3–30 characters (letters, numbers, ., _ or -).", "danger")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
        else:
            try:
                db = get_db()
                db.execute(
                    """INSERT INTO users (name, email, username, password_hash)
                       VALUES (?, ?, ?, ?)""",
                    (name, email, username, generate_password_hash(password)),
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash("That email address or username is already registered.", "danger")
            else:
                flash("Registration complete. Please log in.", "success")
                return redirect(url_for("login"))
        return render_template("register.html")
    return render_template("register.html")


def login_page(required_role):
    if request.method == "POST":
        user = authenticate(
            request.form.get("username", ""),
            request.form.get("password", ""),
            required_role=required_role,
        )
        if user is None:
            flash("Invalid credentials for this login page.", "danger")
        else:
            session.clear()
            session["user"] = user
            destination = request.args.get("next", "")
            parsed_destination = urlsplit(destination)
            if (
                not destination.startswith("/")
                or parsed_destination.netloc
                or parsed_destination.scheme
                or destination.startswith("//")
            ):
                destination = (
                    url_for("admin_dashboard")
                    if user["role"] == "admin"
                    else url_for("dashboard")
                )
            return redirect(destination)
    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        response = login_page("user")
        if response is not None:
            return response
    return render_template("login.html", admin_login=False)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        response = login_page("admin")
        if response is not None:
            return response
    return render_template("login.html", admin_login=True)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    if session["user"]["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    db = get_db()
    stats = db.execute(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(CASE WHEN is_healthy = 1 THEN 1 ELSE 0 END), 0) AS healthy,
                  COALESCE(SUM(CASE WHEN disease_name IN ('Unsupported plant', 'Uncertain result') THEN 1 ELSE 0 END), 0) AS unsupported
           FROM predictions WHERE user_id = ?""",
        (session["user"]["id"],),
    ).fetchone()
    recent = db.execute(
        """SELECT * FROM predictions WHERE user_id = ?
           ORDER BY created_at DESC, id DESC LIMIT 5""",
        (session["user"]["id"],),
    ).fetchall()
    return render_template("dashboard.html", stats=stats, recent=recent)


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if session["user"]["role"] == "admin":
        abort(403)
    if request.method == "GET":
        return render_template("upload.html")

    uploaded = request.files.get("image")
    if uploaded is None or not uploaded.filename:
        flash("Choose a leaf image to upload.", "danger")
        return render_template("upload.html")
    extension = Path(uploaded.filename).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png"}:
        flash("Only JPG, JPEG, and PNG images are supported.", "danger")
        return render_template("upload.html")

    try:
        image_array = prepare_image(uploaded.stream)
    except (PredictionError, UnidentifiedImageError, OSError, ValueError) as exc:
        flash(str(exc), "danger")
        return render_template("upload.html")

    relative_path = f"uploads/{secrets.token_hex(16)}{extension}"
    upload_folder = Path(app.config["UPLOAD_FOLDER"])
    upload_folder.mkdir(parents=True, exist_ok=True)
    saved_path = upload_folder / Path(relative_path).name
    try:
        uploaded.stream.seek(0)
        with Image.open(uploaded.stream) as image:
            expected_format = "JPEG" if extension in {".jpg", ".jpeg"} else "PNG"
            if image.format != expected_format:
                flash("The image content does not match its JPG or PNG file extension.", "danger")
                return render_template("upload.html")
            image.convert("RGB").save(saved_path, format="JPEG" if extension in {".jpg", ".jpeg"} else "PNG")
        label, confidence = predict_image(image_array)
    except PredictionError as exc:
        saved_path.unlink(missing_ok=True)
        flash(str(exc), "warning")
        return render_template("upload.html")
    except (OSError, ValueError) as exc:
        saved_path.unlink(missing_ok=True)
        app.logger.exception("Unable to process uploaded image")
        flash("The image could not be processed. Please try another file.", "danger")
        return render_template("upload.html")

    plant_name, disease_name, is_healthy = disease_from_class(label)
    cursor = get_db().execute(
        """INSERT INTO predictions
           (user_id, image_path, plant_name, disease_name, confidence, is_healthy)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (session["user"]["id"], relative_path, plant_name, disease_name, confidence, int(is_healthy)),
    )
    get_db().commit()
    return redirect(url_for("prediction_result", prediction_id=cursor.lastrowid))


@app.route("/result/<int:prediction_id>")
@login_required
def prediction_result(prediction_id):
    db = get_db()
    if session["user"]["role"] == "admin":
        prediction = db.execute(
            """SELECT p.*, u.username FROM predictions p
               JOIN users u ON u.id = p.user_id WHERE p.id = ?""",
            (prediction_id,),
        ).fetchone()
    else:
        prediction = db.execute(
            "SELECT * FROM predictions WHERE id = ? AND user_id = ?",
            (prediction_id, session["user"]["id"]),
        ).fetchone()
    if prediction is None:
        abort(404)
    unsupported = prediction["disease_name"] in {"Unsupported plant", "Uncertain result"}
    info = None if unsupported else disease_details(prediction["plant_name"], prediction["disease_name"])
    return render_template("result.html", prediction=prediction, info=info, unsupported=unsupported)


@app.route("/history")
@login_required
def history():
    if session["user"]["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    records = get_db().execute(
        """SELECT * FROM predictions WHERE user_id = ?
           ORDER BY created_at DESC, id DESC""",
        (session["user"]["id"],),
    ).fetchall()
    return render_template("history.html", records=records)


@app.route("/history/<int:prediction_id>/delete", methods=["POST"])
@login_required
def delete_prediction(prediction_id):
    if session["user"]["role"] == "admin":
        abort(403)
    db = get_db()
    record = db.execute(
        "SELECT image_path FROM predictions WHERE id = ? AND user_id = ?",
        (prediction_id, session["user"]["id"]),
    ).fetchone()
    if record is None:
        abort(404)
    db.execute(
        "DELETE FROM predictions WHERE id = ? AND user_id = ?",
        (prediction_id, session["user"]["id"]),
    )
    db.commit()
    upload_root = Path(app.config["UPLOAD_FOLDER"]).resolve()
    image_path = (BASE_DIR / "static" / record["image_path"]).resolve()
    if image_path.parent == upload_root and image_path.is_file():
        image_path.unlink()
    flash("Prediction removed from your history.", "success")
    return redirect(url_for("history"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if session["user"]["role"] != "user":
        abort(403)
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        if not name or len(name) > 100:
            flash("Enter a valid full name.", "danger")
        elif password and len(password) < 8:
            flash("New password must contain at least 8 characters.", "danger")
        else:
            if password:
                db.execute(
                    "UPDATE users SET name = ?, password_hash = ? WHERE id = ?",
                    (name, generate_password_hash(password), session["user"]["id"]),
                )
            else:
                db.execute(
                    "UPDATE users SET name = ? WHERE id = ?",
                    (name, session["user"]["id"]),
                )
            db.commit()
            session["user"]["name"] = name
            flash("Profile updated successfully.", "success")
            return redirect(url_for("profile"))
    user = db.execute(
        "SELECT id, name, email, username, created_at FROM users WHERE id = ?",
        (session["user"]["id"],),
    ).fetchone()
    return render_template("profile.html", profile_user=user)


@app.route("/disease-info")
def disease_information():
    return render_template("disease_info.html", diseases=DISEASES, selected=None)


@app.route("/disease-info/<class_name>")
def disease_information_detail(class_name):
    match = next(
        (item for item in DISEASES if item["class_name"].lower() == class_name.lower()),
        None,
    )
    if match is None:
        abort(404)
    return render_template("disease_info.html", diseases=DISEASES, selected=match)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        if not name or len(name) > 100 or len(email) > 254 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ) or not message or len(message) > 4000:
            flash("Please provide a valid name, email, and message (up to 4,000 characters).", "danger")
        else:
            db = get_db()
            db.execute(
                "INSERT INTO contact_messages (name, email, message) VALUES (?, ?, ?)",
                (name, email, message),
            )
            db.commit()
            flash("Your message has been received. Thank you!", "success")
            return redirect(url_for("contact"))
    return render_template("contact.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    stats = db.execute(
        """SELECT (SELECT COUNT(*) FROM users WHERE role = 'user') AS users,
                  COUNT(*) AS predictions,
                  COALESCE(SUM(CASE WHEN is_healthy = 1 THEN 1 ELSE 0 END), 0) AS healthy,
                  COALESCE(SUM(CASE WHEN is_healthy = 0 AND disease_name NOT IN ('Unsupported plant', 'Uncertain result') THEN 1 ELSE 0 END), 0) AS diseased,
                  COALESCE(SUM(CASE WHEN disease_name IN ('Unsupported plant', 'Uncertain result') THEN 1 ELSE 0 END), 0) AS unsupported
           FROM predictions"""
    ).fetchone()
    today = db.execute(
        "SELECT COUNT(*) FROM predictions WHERE substr(created_at, 1, 10) = substr(datetime('now', 'localtime'), 1, 10)"
    ).fetchone()[0]
    disease_rows = db.execute(
        """SELECT disease_name, COUNT(*) AS count FROM predictions
           WHERE disease_name NOT IN ('Unsupported plant', 'Uncertain result')
           GROUP BY disease_name ORDER BY count DESC, disease_name LIMIT 8"""
    ).fetchall()
    recent = db.execute(
        """SELECT p.*, u.username FROM predictions p
           JOIN users u ON u.id = p.user_id
           ORDER BY p.created_at DESC, p.id DESC LIMIT 10"""
    ).fetchall()
    users = db.execute(
        """SELECT id, name, email, username, created_at FROM users
           WHERE role = 'user' ORDER BY created_at DESC LIMIT 10"""
    ).fetchall()
    messages = db.execute(
        "SELECT * FROM contact_messages ORDER BY created_at DESC, id DESC LIMIT 5"
    ).fetchall()
    disease_labels = [row["disease_name"] for row in disease_rows]
    disease_counts = [row["count"] for row in disease_rows]
    return render_template(
        "admin_dashboard.html",
        stats=stats,
        today=today,
        disease_rows=disease_rows,
        disease_labels=disease_labels,
        disease_counts=disease_counts,
        recent=recent,
        users=users,
        messages=messages,
    )


@app.route("/admin/users")
@admin_required
def admin_users():
    users = get_db().execute(
        """SELECT id, name, email, username, created_at FROM users
           WHERE role = 'user' ORDER BY created_at DESC, id DESC"""
    ).fetchall()
    return render_template("admin_users.html", users=users)


@app.route("/admin/predictions")
@admin_required
def admin_predictions():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    page_size = 50
    page = max(1, request.args.get("page", 1, type=int))
    pages = max(1, math.ceil(total / page_size))
    page = min(page, pages)
    records = db.execute(
        """SELECT p.*, u.username FROM predictions p
           JOIN users u ON u.id = p.user_id
           ORDER BY p.created_at DESC, p.id DESC LIMIT ? OFFSET ?""",
        (page_size, (page - 1) * page_size),
    ).fetchall()
    return render_template(
        "admin_predictions.html",
        records=records,
        page=page,
        pages=pages,
        total=total,
    )


@app.errorhandler(413)
def request_too_large(_error):
    flash("Image exceeds the 5 MB upload limit.", "danger")
    return redirect(url_for("upload"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
