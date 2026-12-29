from flask import Blueprint, request, session, jsonify, render_template, redirect, url_for, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db_connection
from functools import wraps

auth_bp = Blueprint('auth', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'Authentication required'}), 401
            dest = url_for('auth.login_page')
            return make_response(f'<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0;url={dest}"><script>window.location.replace("{dest}");</script></head><body>Loading...</body></html>')
        return f(*args, **kwargs)
    return decorated


@auth_bp.route('/auth/login', methods=['GET', 'POST'])
def login_page():
    from flask import current_app
    error = None
    if request.method == 'POST':
        # Handle plain HTML form submission (no JavaScript needed)
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            error = 'Username and password are required.'
        else:
            with get_db_connection(current_app) as conn:
                user = conn.execute(
                    "SELECT * FROM users WHERE username=? OR email=?",
                    (username, username)
                ).fetchone()
                if user and check_password_hash(user['password_hash'], password):
                    conn.execute(
                        "UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?",
                        (user['id'],)
                    )
                    session['user_id'] = user['id']
                    session['username'] = user['username']
                    # Use meta-refresh to force a fresh GET (avoids 302 POST→POST issue)
                    dest = url_for('dashboard_page')
                    resp = make_response(f'''<!DOCTYPE html>
<html><head>
<meta http-equiv="refresh" content="0;url={dest}">
<script>window.location.replace("{dest}");</script>
</head><body>Redirecting...</body></html>''')
                    return resp
                else:
                    error = 'Invalid username or password.'
    if 'user_id' in session:
        dest = url_for('dashboard_page')
        return make_response(f'<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0;url={dest}"><script>window.location.replace("{dest}");</script></head><body>Loading...</body></html>')
    return render_template('login.html', error=error)


@auth_bp.route('/auth/register', methods=['GET', 'POST'])
def register_page():
    from flask import current_app
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not username or not email or not password:
            error = 'All fields are required.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters.'
        else:
            pw_hash = generate_password_hash(password)
            try:
                with get_db_connection(current_app) as conn:
                    cur = conn.execute(
                        "INSERT INTO users (username, email, password_hash) VALUES (?,?,?)",
                        (username, email, pw_hash)
                    )
                    session['user_id'] = cur.lastrowid
                    session['username'] = username
                dest = url_for('dashboard_page')
                resp = make_response(f'''<!DOCTYPE html>
<html><head>
<meta http-equiv="refresh" content="0;url={dest}">
<script>window.location.replace("{dest}");</script>
</head><body>Redirecting...</body></html>''')
                return resp
            except Exception as e:
                error = 'Username or email already registered.' if 'UNIQUE' in str(e) else 'Registration failed.'
    if 'user_id' in session:
        dest = url_for('dashboard_page')
        return make_response(f'<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0;url={dest}"><script>window.location.replace("{dest}");</script></head><body>Loading...</body></html>')
    return render_template('register.html', error=error)


@auth_bp.route('/api/auth/register', methods=['POST'])
def register():
    from flask import current_app
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not username or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    pw_hash = generate_password_hash(password)
    try:
        with get_db_connection(current_app) as conn:
            cur = conn.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?,?,?)",
                (username, email, pw_hash)
            )
            user_id = cur.lastrowid
    except Exception as e:
        if 'UNIQUE' in str(e):
            return jsonify({'error': 'Username or email already registered'}), 409
        return jsonify({'error': 'Registration failed'}), 500

    session['user_id'] = user_id
    session['username'] = username
    return jsonify({'message': 'Registered successfully', 'user': {'id': user_id, 'username': username}}), 201


@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    from flask import current_app
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400

    with get_db_connection(current_app) as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE username=? OR email=?", (username, username)
        ).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            conn.execute("UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?", (user['id'],))
            session['user_id'] = user['id']
            session['username'] = user['username']
            return jsonify({'message': 'Login successful', 'user': {'id': user['id'], 'username': user['username']}})
        return jsonify({'error': 'Invalid credentials'}), 401


@auth_bp.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'})


@auth_bp.route('/logout')
def logout_get():
    session.clear()
    dest = url_for('index')
    return make_response(f'<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0;url={dest}"><script>window.location.replace("{dest}");</script></head><body>Loading...</body></html>')
