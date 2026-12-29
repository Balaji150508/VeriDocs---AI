import os
from flask import Flask, render_template, session, redirect, url_for, jsonify, make_response, request
from werkzeug.middleware.proxy_fix import ProxyFix
from config import Config
from database.db import init_app
from database.models import init_db
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.applications import apps_bp
from routes.documents import docs_bp
from routes.verification import verification_bp
from routes.demo import demo_bp


def _no_cache(response):
    """Add no-cache headers so browsers never serve stale HTML."""
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


class PrefixMiddleware:
    """
    Sets SCRIPT_NAME so Flask's url_for() and redirects include the proxy prefix.
    The workshop CloudFront proxy uses /code/ports/PORT/ as the base path.
    """
    def __init__(self, wsgi_app, prefix):
        self.app = wsgi_app
        self.prefix = prefix.rstrip('/')

    def __call__(self, environ, start_response):
        # Also accept X-Forwarded-Prefix if nginx sends it
        prefix = environ.get('HTTP_X_FORWARDED_PREFIX', '').rstrip('/') or self.prefix

        if prefix:
            environ['SCRIPT_NAME'] = prefix
            path_info = environ.get('PATH_INFO', '')
            if path_info.startswith(prefix):
                environ['PATH_INFO'] = path_info[len(prefix):]
            elif path_info == prefix:
                environ['PATH_INFO'] = '/'

        return self.app(environ, start_response)


def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.jinja_env.auto_reload = True
    app.config.from_object(Config)
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

    # Set the proxy prefix — workshop IDE uses /code/ports/PORT/
    proxy_prefix = os.environ.get('PROXY_PREFIX', f'/code/ports/5000')
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
    app.wsgi_app = PrefixMiddleware(app.wsgi_app, proxy_prefix)

    @app.after_request
    def fix_redirects(response):
        """Fix Location header in redirects to include proxy prefix."""
        if response.status_code in (301, 302, 303, 307, 308):
            location = response.headers.get('Location', '')
            # Get the script name from the current request
            script_name = request.environ.get('SCRIPT_NAME', '')
            if script_name and location.startswith('/') and not location.startswith(script_name):
                response.headers['Location'] = script_name + location
        return response

    @app.after_request
    def add_no_cache(response):
        if 'text/html' in response.content_type:
            return _no_cache(response)
        return response

    @app.context_processor
    def inject_base():
        """Make base_url available in all templates for the <base> tag."""
        script_name = request.environ.get('SCRIPT_NAME', '')
        return {'script_name': script_name}

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs('instance', exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'receipts'), exist_ok=True)

    init_app(app)

    with app.app_context():
        init_db(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(apps_bp)
    app.register_blueprint(docs_bp)
    app.register_blueprint(verification_bp)
    app.register_blueprint(demo_bp)

    def _meta(dest):
        """Return an HTML page that immediately navigates to dest via meta-refresh + JS."""
        return make_response(
            f'<!DOCTYPE html><html><head>'
            f'<meta http-equiv="refresh" content="0;url={dest}">'
            f'<script>window.location.replace("{dest}");</script>'
            f'</head><body>Loading...</body></html>'
        )

    def _login_redirect():
        return _meta(url_for('auth.login_page'))

    # Page routes
    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/dashboard')
    def dashboard_page():
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('dashboard.html', username=session.get('username'))

    @app.route('/services')
    def services_page():
        return render_template('services.html')

    @app.route('/application/new')
    def new_application():
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('application_form.html')

    @app.route('/application/<int:app_id>')
    def application_form(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('application_form.html', app_id=app_id)

    @app.route('/application/<int:app_id>/start')
    def application_start(app_id):
        """Document-first entry: meta-refresh to upload (avoids proxy 302 issue)."""
        if 'user_id' not in session:
            return _login_redirect()
        return _meta(url_for('upload_page', app_id=app_id))

    @app.route('/application/<int:app_id>/upload')
    def upload_page(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('upload.html', app_id=app_id)

    @app.route('/application/<int:app_id>/verify')
    def verification_page(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('verification.html', app_id=app_id)

    @app.route('/application/<int:app_id>/corrections')
    def corrections_page(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('corrections.html', app_id=app_id)

    @app.route('/application/<int:app_id>/autofill')
    def autofill_page(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('autofill.html', app_id=app_id)

    @app.route('/application/<int:app_id>/submit')
    def submission_page(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('submission.html', app_id=app_id)

    @app.route('/application/<int:app_id>/tracking')
    def tracking_page(app_id):
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('tracking.html', app_id=app_id)

    @app.route('/demo')
    def demo_page():
        if 'user_id' not in session:
            return _login_redirect()
        return render_template('demo.html')

    @app.route('/csstest')
    def css_test():
        return render_template('csstest.html')

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': 'Internal server error'}), 500

    return app


application = create_app()

if __name__ == '__main__':
    # use_reloader=False avoids double-process issues behind CloudFront proxy
    application.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False, threaded=True)
