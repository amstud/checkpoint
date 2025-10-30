from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))          # .../backend
FRONT_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend"))

app = Flask(
    __name__,
    template_folder=os.path.join(FRONT_DIR, "templates"),
    static_folder=os.path.join(FRONT_DIR, "static"),
    static_url_path="/static",
)
app.secret_key = "secret_key_test"


DB_PATH = os.environ.get("DB_PATH") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.db")
app.secret_key = os.environ.get("SECRET_KEY", "dev_secret_key")


# --- DB init ---
def init_db():
    conn = sqlite3.connect('DB_PATH')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT,
            password TEXT NOT NULL,
            profile_pic TEXT,
            bio TEXT
        )
    ''')
    conn.commit()
    conn.close()

def add_columns_if_missing():
    conn = sqlite3.connect('DB_PATH')
    c = conn.cursor()
    try: c.execute("ALTER TABLE users ADD COLUMN profile_pic TEXT")
    except sqlite3.OperationalError: pass
    try: c.execute("ALTER TABLE users ADD COLUMN bio TEXT")
    except sqlite3.OperationalError: pass
    conn.commit()
    conn.close()

init_db()
add_columns_if_missing()

# --- Contexte global "user" sûr (évite user undefined) ---
@app.context_processor
def inject_user():
    uname = session.get('username')
    if not uname:
        # Pas connecté : valeurs par défaut sûres
        return {
            "user": None,
            "uname": "Guest",
            "upic": None,
            "_status": "online",
            "_dot": "dot-online",
            "_status_label": "Online",
        }

    # Récupère l'utilisateur en session
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username, profile_pic, bio FROM users WHERE username = ?', (uname,))
    row = c.fetchone()
    conn.close()

    if not row:
        # Session orpheline → fallback
        return {
            "user": None,
            "uname": "Guest",
            "upic": None,
            "_status": "online",
            "_dot": "dot-online",
            "_status_label": "Online",
        }

    user_data = {
        "username": row[0],
        "profile_pic": row[1],
        "bio": row[2] or ""
    }
    # Statut: on n'a pas de colonne -> default online
    return {
        "user": user_data,
        "uname": user_data["username"],
        "upic": user_data["profile_pic"],
        "_status": "online",
        "_dot": "dot-online",
        "_status_label": "Online",
    }

# --- Routes ---
@app.route('/')
def index():
    return render_template('authentification.html')

@app.route('/register', methods=['POST'])
def register():
    username = request.form['username'].strip()
    email = request.form['email'].strip()
    password = request.form['password']

    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ?', (username,))
    if c.fetchone():
        conn.close()
        return "Nom d’utilisateur déjà pris"

    hashed_password = generate_password_hash(password)
    c.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
              (username, email, hashed_password))
    conn.commit()
    conn.close()
    return redirect('/')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username'].strip()
    password = request.form['password']

    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT password FROM users WHERE username = ?', (username,))
    result = c.fetchone()
    conn.close()

    if result and check_password_hash(result[0], password):
        session['username'] = username
        return redirect('/home')
    return "Nom d’utilisateur ou mot de passe incorrect"

@app.route('/home')
def home():
    if 'username' not in session:
        return redirect('/')

    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username, profile_pic, bio FROM users WHERE username = ?', (session['username'],))
    user = c.fetchone()
    conn.close()

    if user:
        user_data = {
            'username': user[0],
            'profile_pic': user[1],
            'bio': user[2] or ''
        }
        return render_template('home.html', user=user_data)
    else:
        return redirect('/')

@app.route('/schedule')
def schedule():
    # Même si tu n’envoies pas "user" ici, le context_processor le fournira.
    if 'username' not in session:
        return redirect('/')
    return render_template('schedule.html')

@app.route('/settings')
def settings():
    if 'username' not in session:
        return redirect('/')

    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username, email, bio, profile_pic FROM users WHERE username = ?', (session['username'],))
    user = c.fetchone()
    conn.close()

    if user:
        user_data = {
            'username': user[0],
            'email': user[1],
            'bio': user[2],
            'profile_pic': user[3]
        }
        return render_template('settings.html', user=user_data)
    else:
        return redirect('/')

@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect('/')

    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username, bio, profile_pic FROM users WHERE username = ?', (session['username'],))
    user = c.fetchone()
    conn.close()

    if user:
        user_data = {
            'username': user[0],
            'bio': user[1] if user[1] else "",
            'profile_pic': user[2] if user[2] else None
        }
        return render_template('profile.html', user=user_data)
    else:
        return redirect('/')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect('/')

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'username' not in session:
        return redirect('/')

    username = request.form['username'].strip()
    email = request.form['email'].strip()
    password = request.form['password']
    bio = request.form.get('bio', '').strip()
    avatar_file = request.files.get('avatar')
    profile_pic = None

    if avatar_file and avatar_file.filename != '':
        import base64
        profile_pic = base64.b64encode(avatar_file.read()).decode('utf-8')

    conn = sqlite3.connect('users.db')
    c = conn.cursor()

    c.execute('SELECT id FROM users WHERE username = ? AND username != ?', (username, session['username']))
    if c.fetchone():
        conn.close()
        return "Nom d’utilisateur déjà pris"

    if password and profile_pic:
        hashed = generate_password_hash(password)
        c.execute('''
            UPDATE users SET username=?, email=?, password=?, profile_pic=?, bio=? WHERE username=?
        ''', (username, email, hashed, profile_pic, bio, session['username']))
    elif password:
        hashed = generate_password_hash(password)
        c.execute('''
            UPDATE users SET username=?, email=?, password=?, bio=? WHERE username=?
        ''', (username, email, hashed, bio, session['username']))
    elif profile_pic:
        c.execute('''
            UPDATE users SET username=?, email=?, profile_pic=?, bio=? WHERE username=?
        ''', (username, email, profile_pic, bio, session['username']))
    else:
        c.execute('''
            UPDATE users SET username=?, email=?, bio=? WHERE username=?
        ''', (username, email, bio, session['username']))

    conn.commit()
    conn.close()

    session['username'] = username
    return redirect('/home')

if __name__ == "__main__":
    app.run(debug=True)
