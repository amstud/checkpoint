from flask import Flask, render_template, request, redirect, session, g, flash, url_for
import sqlite3
import os
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
import base64
from authlib.integrations.flask_client import OAuth
from authlib.integrations.base_client.errors import MismatchingStateError
import json
import secrets
import datetime
from dotenv import load_dotenv   # <<< AJOUT

# --- Dirs ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))          # .../backend
FRONT_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend"))

# Charger le fichier .env situé dans le même dossier que app.py
load_dotenv(os.path.join(BASE_DIR, ".env"))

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

    # Users
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT,
            profile_pic TEXT,
            bio TEXT,
            theme TEXT DEFAULT 'dark',
            primary_color TEXT,
            bg_color TEXT,
            ink_color TEXT,
            status TEXT DEFAULT 'online'
        )
        """
    )

    # Friendships (symmetric links stored twice: (A,B) and (B,A))
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS friends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT NOT NULL,
            friend TEXT NOT NULL,
            UNIQUE(user, friend)
        )
        """
    )

    # -----------------------------------
    # PLANNING TABLE (no duplicates)
    # -----------------------------------
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS planning (
            user TEXT NOT NULL,
            cell_id INTEGER NOT NULL,
            content TEXT,
            state TEXT CHECK(state IN ('available', 'unavailable')),
            week TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user, cell_id, week)
        )
        """
    )

    # Friend requests
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS friend_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_user TEXT NOT NULL,
            to_user TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',  -- pending / accepted / declined
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(from_user, to_user)
        )
        """
    )
    # Password reset tokens
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS password_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            token TEXT NOT NULL,
            expires_at TEXT NOT NULL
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
        "ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'online'",
    ]:
        try:
            c.execute(sql)
        except sqlite3.OperationalError:
            # column already exists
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
    """Load the current user into g.user (or None)."""
    g.user = None
    uname = session.get("username")
    if not uname:
        return
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        """
        SELECT username, profile_pic, bio, theme,
               primary_color, bg_color, ink_color, status
        FROM users
        WHERE username = ?
        """,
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
            "status": row[7] or "online",
        }


@app.context_processor
def inject_globals():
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

    status = (user and user.get("status")) or "online"
    if status not in ("online", "idle", "dnd", "invisible"):
        status = "online"

    dot_class = {
        "online": "dot-online",
        "idle": "dot-idle",
        "dnd": "dot-dnd",
        "invisible": "dot-invisible",
    }.get(status, "dot-online")

    if status == "dnd":
        status_label = "Do Not Disturb"
    else:
        status_label = status.capitalize()

    # avatar_url : URL http(s) ou data:base64
    avatar_url = None
    if user:
        pic = user.get("profile_pic")
        if pic:
            if pic.startswith("http"):
                avatar_url = pic
            else:
                avatar_url = f"data:image/png;base64,{pic}"

    return {
        "user": user,
        "current_theme": theme,
        "custom_css_vars": custom_css_vars,
        "_status": status,
        "_dot": dot_class,
        "_status_label": status_label,
        "avatar_url": avatar_url,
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
        return "Username is already taken", 400

    c.execute("SELECT 1 FROM users WHERE email = ?", (email,))
    if c.fetchone():
        conn.close()
        return "Email is already used by another account", 400

    MAX_USERNAME_LEN = 20
    if len(username) > MAX_USERNAME_LEN:
        conn.close()
        return f"Username must not exceed {MAX_USERNAME_LEN} characters.", 400

    MAX_LEN = 20

    import re
    pwd = password

    if " " in pwd:
        conn.close()
        return "Password must not contain spaces.", 400

    if len(pwd) > MAX_LEN:
        conn.close()
        return f"Password must not exceed {MAX_LEN} characters.", 400

    # Existing rules: minimum length, one special char, one digit
    if len(pwd) < 8:
        conn.close()
        return "Password must be at least 8 characters long.", 400

    if not re.search(r"[0-9]", pwd):
        conn.close()
        return "Password must contain at least one digit.", 400

    if not re.search(r"[!@#$%^&*(),.?\":{}|<>-_]", pwd):
        conn.close()
        return "Password must contain at least one special character.", 400

    hashed_password = generate_password_hash(password)
    c.execute(
        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
        (username, email, hashed_password),
    )
    conn.commit()
    conn.close()
    return redirect("/")

# Config SMTP (exemple avec Gmail)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME')

mail = Mail(app)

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
    return "Incorrect username or password", 401

@app.route("/forgot", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()

        conn = get_conn()
        c = conn.cursor()

        # Check if email exists
        c.execute("SELECT username FROM users WHERE email = ?", (email,))
        row = c.fetchone()

        if not row:
            conn.close()
            return render_template("forgot.html", error="No account found with this email")

        token = secrets.token_hex(32)
        expires = (datetime.datetime.utcnow() + datetime.timedelta(minutes=15)).isoformat()

        c.execute(
            "INSERT INTO password_resets (email, token, expires_at) VALUES (?, ?, ?)",
            (email, token, expires),
        )
        conn.commit()
        conn.close()

        reset_link = f"http://localhost:5000/reset_password/{token}"

        # Envoi email réel
        msg = Message(
            subject="Réinitialisation de votre mot de passe",
            recipients=[email],
            body=f"Bonjour,\n\nPour réinitialiser votre mot de passe, cliquez sur ce lien : {reset_link}\n\nCe lien expire dans 15 minutes.\n\nCordialement,\nL'équipe Checkpoint"
        )

        try:
            mail.send(msg)
        except Exception as e:
            print("Erreur envoi email :", e)

        # For development (no e-mail server needed)
        print("=== LIEN DE RÉINITIALISATION ===")
        print(reset_link)

        return render_template(
            "forgot.html",
            success="If an account with this email exists, the email was sent."
        )

    return render_template("forgot.html")

@app.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    conn = get_conn()
    c = conn.cursor()

    c.execute(
        "SELECT email, expires_at FROM password_resets WHERE token = ?",
        (token,),
    )
    row = c.fetchone()

    if not row:
        conn.close()
        return "Lien invalide", 400

    email, expires_at = row
    if datetime.datetime.fromisoformat(expires_at) < datetime.datetime.utcnow():
        conn.close()
        return "Lien expiré", 400

    if request.method == "POST":
        new_pass = request.form.get("password", "")
        hashed = generate_password_hash(new_pass)

        # Update user password
        c.execute(
            "UPDATE users SET password = ? WHERE email = ?",
            (hashed, email),
        )

        # Delete the used token
        c.execute("DELETE FROM password_resets WHERE token = ?", (token,))

        conn.commit()
        conn.close()
        return redirect("/")

    conn.close()
    return render_template("reset_password.html", token=token)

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

@app.route('/delete_account', methods=['POST'])
def delete_account():
    if 'username' not in session:
        flash('You must be logged in to delete your account.', 'error')
        return redirect(url_for('index'))

    username = session['username']
    conn = get_conn()
    c = conn.cursor()

    try:
        # Supprimer l'utilisateur
        c.execute("DELETE FROM users WHERE username = ?", (username,))

        # Supprimer ses amis (les deux côtés)
        c.execute("DELETE FROM friends WHERE user = ? OR friend = ?", (username, username))

        # Supprimer ses demandes d'amis
        c.execute("DELETE FROM friend_requests WHERE from_user = ? OR to_user = ?", (username, username))

        # Supprimer ses plannings
        c.execute("DELETE FROM planning WHERE user = ?", (username,))

        conn.commit()
        conn.close()

        # Déconnexion
        session.pop('username', None)

        flash('Your account has been deleted.', 'success')
        return redirect(url_for('index'))

    except Exception as e:
        conn.rollback()
        conn.close()
        flash('An error occurred while deleting your account.', 'error')
        return redirect(url_for('settings'))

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

    # POST → save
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

@app.route("/update_profile", methods=["POST"])
def update_profile():
    if "username" not in session:
        return redirect("/")

    # Champs du formulaire "My Account"
    username = request.form.get("username", "").strip()
    email    = request.form.get("email", "").strip()
    password = request.form.get("password", "")  # peut être vide
    bio      = request.form.get("bio", "").strip()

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

    # Vérifier que l'email n'est pas déjà pris par un autre compte
    c.execute(
        "SELECT id FROM users WHERE email = ? AND username != ?",
        (email, session["username"]),
    )
    if c.fetchone():
        conn.close()
        return "Email is already used by another account", 400

    MAX_USERNAME_LEN = 20
    if len(username) > MAX_USERNAME_LEN:
        conn.close()
        return f"Username must not exceed {MAX_USERNAME_LEN} characters.", 400

    # --- Vérification du mot de passe UNIQUEMENT si l'utilisateur veut le changer ---
    hashed_password = None
    if password:  # => l'utilisateur a saisi quelque chose
        MAX_LEN = 32
        import re
        pwd = password

        if " " in pwd:
            conn.close()
            return "Password must not contain spaces.", 400

        if len(pwd) > MAX_LEN:
            conn.close()
            return f"Password must not exceed {MAX_LEN} characters.", 400

        if len(pwd) < 8:
            conn.close()
            return "Password must be at least 8 characters long.", 400

        if not re.search(r"[0-9]", pwd):
            conn.close()
            return "Password must contain at least one digit.", 400

        if not re.search(r"[!@#$%^&*(),.?\":{}|<>-_]", pwd):
            conn.close()
            return "Password must contain at least one special character.", 400

        hashed_password = generate_password_hash(password)

    # Vérifier que le nouveau username n'est pas déjà pris par quelqu'un d'autre
    c.execute(
        "SELECT id FROM users WHERE username = ? AND username != ?",
        (username, session["username"]),
    )
    if c.fetchone():
        conn.close()
        return "Username is already taken", 400

    # Construction dynamique de la requête UPDATE
    fields = ["username = ?", "email = ?", "bio = ?"]
    params = [username, email, bio]

    if hashed_password is not None:
        fields.append("password = ?")
        params.append(hashed_password)

    if profile_pic:
        fields.append("profile_pic = ?")
        params.append(profile_pic)

    params.append(session["username"])
    sql = f"UPDATE users SET {', '.join(fields)} WHERE username = ?"
    c.execute(sql, tuple(params))
    conn.commit()
    conn.close()

    # Si le username a changé, mettre à jour la session
    session["username"] = username
    return redirect("/settings")

# ---------------------------
# Friends / friend requests
# ---------------------------

def _get_friend_context(username: str):
    """Return (friends_list, incoming_requests, outgoing_requests) for a user.

    friends_list = [{username, status, profile_pic}, ...]
    incoming_requests = [{id, from_user, profile_pic}, ...]
    """
    conn = get_conn()
    c = conn.cursor()

    # Accepted friends (with status + avatar)
    c.execute(
        """
        SELECT u.username, u.status, u.profile_pic
        FROM friends f
        JOIN users u ON u.username = f.friend
        WHERE f.user = ?
        ORDER BY u.username COLLATE NOCASE
        """,
        (username,),
    )
    friends_rows = c.fetchall()

    # Incoming requests (pending) + requester's avatar
    c.execute(
        """
        SELECT fr.id, fr.from_user, u.profile_pic
        FROM friend_requests fr
        JOIN users u ON u.username = fr.from_user
        WHERE fr.to_user = ? AND fr.status = 'pending'
        ORDER BY fr.created_at ASC
        """,
        (username,),
    )
    incoming_rows = c.fetchall()

    # Outgoing requests
    c.execute(
        "SELECT id, to_user, status FROM friend_requests "
        "WHERE from_user = ? ORDER BY created_at DESC",
        (username,),
    )
    outgoing_rows = c.fetchall()

    conn.close()

    friends_list = [
        {
            "username": r[0],
            "status": (r[1] or "online").lower(),
            "profile_pic": r[2],
        }
        for r in friends_rows
    ]

    incoming_requests = [
        {"id": r[0], "from_user": r[1], "profile_pic": r[2]}
        for r in incoming_rows
    ]

    outgoing_requests = [
        {"id": r[0], "to_user": r[1], "status": r[2]}
        for r in outgoing_rows
    ]

    return friends_list, incoming_requests, outgoing_requests

@app.route("/friends")
def friends():
    if "username" not in session:
        return redirect("/")

    username = session["username"]
    friends_list, incoming_requests, outgoing_requests = _get_friend_context(username)

    view = request.args.get("view", "online")
    if view not in ("online", "all"):
        view = "online"

    return render_template(
        "friends.html",
        friends=friends_list,
        incoming_requests=incoming_requests,
        outgoing_requests=outgoing_requests,
        view=view,
    )

@app.route("/friends/add")
def friends_add():
    if "username" not in session:
        return redirect("/")

    username = session["username"]
    friends_list, incoming_requests, outgoing_requests = _get_friend_context(username)

    return render_template(
        "friends_add.html",
        friends=friends_list,
        incoming_requests=incoming_requests,
        outgoing_requests=outgoing_requests,
    )

@app.route("/add_friend", methods=["POST"])
def add_friend():
    """Create a friend request (pending) with feedback messages."""
    if "username" not in session:
        return redirect("/")

    current = session["username"]
    friend_name = (request.form.get("friend") or "").strip()

    if not friend_name:
        flash("Enter a username.", "error")
        return redirect("/friends/add")

    if friend_name == current:
        flash("You can't add yourself.", "error")
        return redirect("/friends/add")

    conn = get_conn()
    c = conn.cursor()

    # Check that the user exists
    c.execute("SELECT 1 FROM users WHERE username = ?", (friend_name,))
    if not c.fetchone():
        conn.close()
        flash("This user does not exist.", "error")
        return redirect("/friends/add")

    # Already friends?
    c.execute(
        "SELECT 1 FROM friends WHERE user = ? AND friend = ?",
        (current, friend_name),
    )
    if c.fetchone():
        conn.close()
        flash("You are already friends.", "info")
        return redirect("/friends/add")

    # Friend request already sent BY you and still pending?
    c.execute(
        """
        SELECT status FROM friend_requests
        WHERE from_user = ? AND to_user = ?
        ORDER BY id DESC LIMIT 1
        """,
        (current, friend_name),
    )
    row = c.fetchone()
    if row and row[0] == "pending":
        conn.close()
        flash("You already sent a friend request to this user.", "info")
        return redirect("/friends/add")

    # Existing pending incoming request from them?
    c.execute(
        """
        SELECT id, status FROM friend_requests
        WHERE from_user = ? AND to_user = ?
        ORDER BY id DESC LIMIT 1
        """,
        (friend_name, current),
    )
    row = c.fetchone()
    if row and row[1] == "pending":
        conn.close()
        flash(
            "This user already sent you a request. Go to the Messages tab to accept it.",
            "info",
        )
        return redirect("/friends/add")

    # Otherwise: create / reactivate a new request
    c.execute(
        """
        INSERT INTO friend_requests (from_user, to_user, status)
        VALUES (?, ?, 'pending')
        ON CONFLICT(from_user, to_user)
        DO UPDATE SET status = 'pending', created_at = CURRENT_TIMESTAMP
        """,
        (current, friend_name),
    )

    conn.commit()
    conn.close()
    flash(f"Friend request sent to {friend_name}.", "success")
    return redirect("/friends/add")

@app.route("/friend_requests/<int:req_id>/accept", methods=["POST"])
def accept_friend_request(req_id):
    """Accept a friend request: create the friendship and mark request as accepted."""
    if "username" not in session:
        return redirect("/")

    current = session["username"]

    conn = get_conn()
    c = conn.cursor()

    # Fetch the request
    c.execute(
        "SELECT from_user, to_user, status FROM friend_requests WHERE id = ?",
        (req_id,),
    )
    row = c.fetchone()
    if not row:
        conn.close()
        return redirect("/friends")

    from_user, to_user, status = row

    # Only the receiver can accept
    if to_user != current or status != "pending":
        conn.close()
        return redirect("/friends")

    # Mark as accepted
    c.execute(
        "UPDATE friend_requests SET status = 'accepted' WHERE id = ?",
        (req_id,),
    )

    # Create friendship links in both directions
    c.execute(
        "INSERT OR IGNORE INTO friends (user, friend) VALUES (?, ?)",
        (from_user, to_user),
    )
    c.execute(
        "INSERT OR IGNORE INTO friends (user, friend) VALUES (?, ?)",
        (to_user, from_user),
    )

    conn.commit()
    conn.close()
    return redirect("/friends")

@app.route("/remove_friend/<friend>", methods=["POST"])
def remove_friend(friend):
    """Remove the friendship in both directions, without flashing on Add Friend page."""
    if "username" not in session:
        return redirect("/")

    current = session["username"]

    conn = get_conn()
    c = conn.cursor()

    # Delete the relationship in both directions
    c.execute("DELETE FROM friends WHERE user = ? AND friend = ?", (current, friend))
    c.execute("DELETE FROM friends WHERE user = ? AND friend = ?", (friend, current))

    conn.commit()
    conn.close()

    # No flash, just go back to the friends list (All view)
    return redirect("/friends?view=all")

# ---------------------------
# Persistent status (profile panel)
# ---------------------------
@app.route("/set_status", methods=["POST"])
def set_status():
    """Update the current user's status."""
    if "username" not in session:
        return {"error": "unauthenticated"}, 401

    # Support JSON or form
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        new_status = (payload.get("status") or "").strip().lower()
    else:
        new_status = (request.form.get("status") or "").strip().lower()

    allowed = {"online", "idle", "dnd", "invisible"}
    if new_status not in allowed:
        return {"error": "invalid status"}, 400

    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "UPDATE users SET status = ? WHERE username = ?",
        (new_status, session["username"]),
    )
    conn.commit()
    conn.close()

    session["status"] = new_status
    return {"ok": True, "status": new_status}

oauth = OAuth(app)

# Google (OpenID complet)
oauth.register(
    name="google",
    client_id=os.environ.get("GOOGLE_CLIENT_ID"),
    client_secret=os.environ.get("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    api_base_url="https://openidconnect.googleapis.com/v1/",  # <- important
    client_kwargs={"scope": "openid email profile"},
)

# Facebook
oauth.register(
    name='facebook',
    client_id=os.environ.get("FACEBOOK_CLIENT_ID"),
    client_secret=os.environ.get("FACEBOOK_CLIENT_SECRET"),
    access_token_url='https://graph.facebook.com/v10.0/oauth/access_token',
    authorize_url='https://www.facebook.com/v10.0/dialog/oauth',
    api_base_url='https://graph.facebook.com/',
    client_kwargs={'scope': 'email'},
)

# --- OAuth: start auth redirects ---
@app.route("/auth/google")
def auth_google():
    redirect_uri = url_for("auth_google_callback", _external=True)
    print("Redirect URI =", redirect_uri)  # debug
    return oauth.google.authorize_redirect(redirect_uri)

@app.route("/auth/google/callback")
def auth_google_callback():
    # Si l'utilisateur clique sur "Annuler"
    if "error" in request.args:
        flash("Connexion Google annulée.", "error")
        return redirect("/")

    # Récupération du token + des infos user
    token = oauth.google.authorize_access_token()
    resp = oauth.google.get("userinfo")
    userinfo = resp.json()

    email = userinfo.get("email")
    profile_pic_google = userinfo.get("picture")
    base_username = (email or "").split("@")[0]

    if not email:
        flash("Impossible de récupérer l'email depuis Google.", "error")
        return redirect("/")

    conn = get_conn()
    c = conn.cursor()

    # 1) On cherche l'utilisateur EXISTANT par email
    c.execute(
        "SELECT id, username, profile_pic FROM users WHERE email = ?",
        (email,),
    )
    row = c.fetchone()

    if row is None:
        # 2) Nouvel utilisateur -> on doit trouver un username libre
        username = base_username
        suffix = 1
        while True:
            c.execute("SELECT 1 FROM users WHERE username = ?", (username,))
            if not c.fetchone():
                break
            username = f"{base_username}{suffix}"
            suffix += 1

        c.execute(
            "INSERT INTO users (username, email, profile_pic) VALUES (?, ?, ?)",
            (username, email, profile_pic_google),
        )
        conn.commit()
        session["username"] = username
    else:
        user_id, db_username, db_profile_pic = row

        # 3) Utilisateur déjà existant :
        #    - on garde SON username actuel (db_username)
        #    - on NE REMPLACE la photo QUE s'il n'en a pas encore
        if not db_profile_pic and profile_pic_google:
            c.execute(
                "UPDATE users SET profile_pic = ? WHERE id = ?",
                (profile_pic_google, user_id),
            )
            conn.commit()

        session["username"] = db_username

    conn.close()
    return redirect("/home")


@app.route("/auth/facebook")
def auth_facebook():
    redirect_uri = url_for("auth_facebook_callback", _external=True)
    return oauth.facebook.authorize_redirect(redirect_uri)

@app.route("/auth/facebook/callback")
def auth_facebook_callback():
    token = oauth.facebook.authorize_access_token()
    # get user info — request email and picture
    resp = oauth.facebook.get(
        "me?fields=id,name,email,picture.type(large)"
    )
    userinfo = resp.json()
    email = userinfo.get("email")
    name = userinfo.get("name", "")
    fb_id = userinfo.get("id")

    # username par défaut à partir de l'email ou du nom/ID
    default_username = (email or name or fb_id or "user").split("@")[0].replace(" ", "_")

    profile_pic = None
    pic = userinfo.get("picture")
    if pic and isinstance(pic, dict):
        data = pic.get("data")
        if data:
            profile_pic = data.get("url")

    conn = get_conn()
    c = conn.cursor()

    # Comme pour Google : priorité à l'email si présent
    if email:
        c.execute("SELECT id, username FROM users WHERE email = ?", (email,))
        row = c.fetchone()
    else:
        # Pas d'email → on essaie via username par défaut
        c.execute("SELECT id, username FROM users WHERE username = ?", (default_username,))
        row = c.fetchone()

    if row:
        user_id, db_username = row
        if profile_pic:
            c.execute(
                "UPDATE users SET profile_pic = ? WHERE id = ?",
                (profile_pic, user_id),
            )
            conn.commit()
        conn.close()

        session["username"] = db_username
        return redirect("/home")

    # Sinon création d'un nouvel utilisateur, en s'assurant que le username est unique
    base_username = default_username or "user"
    candidate = base_username
    suffix = 1
    while True:
        c.execute("SELECT 1 FROM users WHERE username = ?", (candidate,))
        if not c.fetchone():
            break
        suffix += 1
        candidate = f"{base_username}{suffix}"

    username = candidate

    c.execute(
        "INSERT INTO users (username, email, profile_pic) VALUES (?, ?, ?)",
        (username, email, profile_pic),
    )
    conn.commit()
    conn.close()

    session["username"] = username
    return redirect("/home")


# ---------------------------
# API PLANNING (Schedule)
# ---------------------------

@app.route("/api/planning", methods=["GET"])
def api_get_planning():
    if "username" not in session:
        return {"error": "unauthenticated"}, 401

    username = session["username"]
    week = request.args.get("week")

    if not week:
        return {"error": "missing week"}, 400

    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        SELECT cell_id, content, state
        FROM planning
        WHERE user = ? AND week = ?
        ORDER BY cell_id ASC
    """, (username, week))

    rows = c.fetchall()
    conn.close()

    items = [{"cell_id": r[0], "content": r[1] or "", "state": r[2]} for r in rows]

    return {"items": items}, 200


@app.route("/api/planning", methods=["POST"])
def api_save_planning():
    if "username" not in session:
        return {"error": "unauthenticated"}, 401

    username = session["username"]

    payload = request.get_json()
    week = payload.get("week")
    items = payload.get("items", [])

    if not week:
        return {"error": "missing week"}, 400

    conn = get_conn()
    c = conn.cursor()

    for it in items:
        cell_id = it["cell_id"]
        content = it["content"]
        state = it["state"]

        c.execute("""
            INSERT INTO planning (user, cell_id, content, state, week)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user, cell_id, week)
            DO UPDATE SET
                content = excluded.content,
                state = excluded.state,
                updated_at = CURRENT_TIMESTAMP
        """, (username, cell_id, content, state, week))

    conn.commit()
    conn.close()

    return {"ok": True}, 200


# -----------
# Run local
# -----------
if __name__ == "__main__":
    app.run(debug=True, host="localhost")
