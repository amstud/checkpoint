from flask import Flask, render_template, request, redirect, session, g
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
import base64

# --- Dirs ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))          # .../backend
FRONT_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend"))

# --- Flask app ---
app = Flask(
    __name__,
    template_folder=os.path.join(FRONT_DIR, "templates"),
    static_folder=os.path.join(FRONT_DIR, "static"),
    static_url_path="/static",
)

# Secret key (ENV > fallback)
app.secret_key = os.environ.get("SECRET_KEY", "dev_secret_key")

# --- DB path (ENV > fallback) ---
DB_PATH = os.environ.get("DB_PATH") or os.path.join(BASE_DIR, "users.db")

# --- Small helper ---
def get_conn():
    return sqlite3.connect(DB_PATH)

# --- DB init ---
def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT,
            password TEXT NOT NULL,
            profile_pic TEXT,
            bio TEXT,
            theme TEXT DEFAULT 'dark',
            primary_color TEXT,
            bg_color TEXT,
            ink_color TEXT
        )
        """
    )
    conn.commit()
    conn.close()

def add_columns_if_missing():
    conn = get_conn()
    c = conn.cursor()
    for sql in [
        "ALTER TABLE users ADD COLUMN profile_pic TEXT",
        "ALTER TABLE users ADD COLUMN bio TEXT",
        "ALTER TABLE users ADD COLUMN theme TEXT DEFAULT 'dark'",
        "ALTER TABLE users ADD COLUMN primary_color TEXT",
        "ALTER TABLE users ADD COLUMN bg_color TEXT",
        "ALTER TABLE users ADD COLUMN ink_color TEXT",
    ]:
        try:
            c.execute(sql)
        except sqlite3.OperationalError:
            pass
    conn.commit()
    conn.close()

init_db()
add_columns_if_missing()

# ----------------------
#  Auth / user loading
# ----------------------
@app.before_request
def load_user():
    """Charge l'utilisateur courant dans g.user (ou None)."""
    g.user = None
    uname = session.get("username")
    if not uname:
        return
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "SELECT username, profile_pic, bio, theme, primary_color, bg_color, ink_color "
        "FROM users WHERE username = ?",
        (uname,),
    )
    row = c.fetchone()
    conn.close()
    if row:
        g.user = {
            "username": row[0],
            "profile_pic": row[1],
            "bio": row[2] or "",
            "theme": row[3] or "dark",
            "primary_color": row[4] or "#FFD400",
            "bg_color": row[5] or "#1a1a1a",
            "ink_color": row[6] or "#111111",
        }

@app.context_processor
def inject_globals():
    """
    1) Injecte 'user' (ou None) pour éviter Jinja 'user is undefined'.
    2) Injecte 'current_theme' et, si custom, des CSS variables à surcharger.
    """
    user = getattr(g, "user", None)
    theme = (user and user.get("theme")) or "dark"

    custom_css_vars = {}
    if theme == "custom" and user:
        custom_css_vars = {
            "--primary-color": user.get("primary_color") or "#FFD400",
            "--bg-dark-1": user.get("bg_color") or "#0b0b0b",
            "--bg-dark-2": user.get("bg_color") or "#1a1a1a",
            "--primary-ink": user.get("ink_color") or "#111111",
        }

    # statut par défaut
    _status = "online"
    _dot = "dot-online"
    _status_label = "Online"

    return {
        "user": user,
        "current_theme": theme,
        "custom_css_vars": custom_css_vars,
        "_status": _status,
        "_dot": _dot,
        "_status_label": _status_label,
    }

# ---------
# Routes
# ---------
@app.route("/")
def index():
    return render_template("authentification.html")

@app.route("/register", methods=["POST"])
def register():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not username or not email or not password:
        return "Missing fields", 400

    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT 1 FROM users WHERE username = ?", (username,))
    if c.fetchone():
        conn.close()
        return "Nom d’utilisateur déjà pris", 400

    hashed_password = generate_password_hash(password)
    c.execute(
        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
        (username, email, hashed_password),
    )
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not username or not password:
        return "Missing credentials", 400

    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()

    if row and check_password_hash(row[0], password):
        session["username"] = username
        return redirect("/home")
    return "Nom d’utilisateur ou mot de passe incorrect", 401

@app.route("/home")
def home():
    if "username" not in session:
        return redirect("/")
    return render_template("home.html")

@app.route("/schedule")
def schedule():
    if "username" not in session:
        return redirect("/")
    return render_template("schedule.html")

@app.route("/settings")
def settings():
    if "username" not in session:
        return redirect("/")
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "SELECT username, email, bio, profile_pic, theme, primary_color, bg_color, ink_color "
        "FROM users WHERE username = ?",
        (session["username"],),
    )
    u = c.fetchone()
    conn.close()
    if not u:
        return redirect("/")
    user_data = {
        "username": u[0],
        "email": u[1],
        "bio": u[2] or "",
        "profile_pic": u[3],
        "theme": u[4] or "dark",
        "primary_color": u[5] or "#FFD400",
        "bg_color": u[6] or "#1a1a1a",
        "ink_color": u[7] or "#111111",
    }
    return render_template("settings.html", user=user_data)

@app.route("/profile")
def profile():
    if "username" not in session:
        return redirect("/")

    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "SELECT username, bio, profile_pic FROM users WHERE username = ?",
        (session["username"],),
    )
    u = c.fetchone()
    conn.close()

    if not u:
        return redirect("/")

    user_data = {
        "username": u[0],
        "bio": u[1] or "",
        "profile_pic": u[2],
    }
    return render_template("profile.html", user=user_data)

@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect("/")

# ---------------------------
# Appearance settings
# ---------------------------
@app.route("/settings/appearance", methods=["GET", "POST"])
def settings_appearance():
    if "username" not in session:
        return redirect("/")

    if request.method == "GET":
        conn = get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT theme, primary_color, bg_color, ink_color FROM users WHERE username = ?",
            (session["username"],),
        )
        row = c.fetchone()
        conn.close()

        user_theme = {
            "theme": (row[0] if row and row[0] else "dark"),
            "primary_color": (row[1] if row and row[1] else "#FFD400"),
            "bg_color": (row[2] if row and row[2] else "#1a1a1a"),
            "ink_color": (row[3] if row and row[3] else "#111111"),
        }
        return render_template("settings_appearance.html", user=user_theme)

    # POST → sauvegarde
    theme = (request.form.get("theme") or "dark").strip()
    primary_color = request.form.get("primary_color") or None
    bg_color = request.form.get("bg_color") or None
    ink_color = request.form.get("ink_color") or None

    conn = get_conn()
    c = conn.cursor()
    c.execute(
        """
        UPDATE users
        SET theme = ?, primary_color = ?, bg_color = ?, ink_color = ?
        WHERE username = ?
        """,
        (theme, primary_color, bg_color, ink_color, session["username"]),
    )
    conn.commit()
    conn.close()

    return redirect("/settings/appearance")

# ---------------------------
# Profile update (account) — UNIQUE
# ---------------------------
@app.route("/update_profile", methods=["POST"])
def update_profile():
    if "username" not in session:
        return redirect("/")

    # Champs du formulaire "My Account"
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    bio = request.form.get("bio", "").strip()

    # Avatar (optionnel)
    avatar_file = request.files.get("avatar")
    profile_pic = None
    if avatar_file and avatar_file.filename:
        profile_pic = base64.b64encode(avatar_file.read()).decode("utf-8")

    # Vérifs de base
    if not username or not email:
        return "Username and email are required", 400

    conn = get_conn()
    c = conn.cursor()

    # username déjà pris par un autre ?
    c.execute("SELECT id FROM users WHERE username = ? AND username != ?", (username, session["username"]))
    if c.fetchone():
        conn.close()
        return "Nom d’utilisateur déjà pris", 400

    # Build UPDATE dynamique
    fields = ["username = ?", "email = ?", "bio = ?"]
    params = [username, email, bio]

    if password:
        fields.append("password = ?")
        params.append(generate_password_hash(password))
    if profile_pic:
        fields.append("profile_pic = ?")
        params.append(profile_pic)

    params.append(session["username"])
    sql = f"UPDATE users SET {', '.join(fields)} WHERE username = ?"
    c.execute(sql, tuple(params))
    conn.commit()
    conn.close()

    # maj session si le pseudo change
    session["username"] = username
    return redirect("/settings")

# -----------
# Run local
# -----------
if __name__ == "__main__":
    app.run(debug=True)
