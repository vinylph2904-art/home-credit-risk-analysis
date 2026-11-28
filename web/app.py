"""Flask entry point: configure the application and register its modules."""
import os
from pathlib import Path
import secrets
import sys

from flask import Flask

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from web import runtime
from web.auth import configure_auth
from web.user_routes import configure_user_routes
from web.presentation import register_template_filters
from web.hooks import register_hooks
from web import dashboard_routes, application_routes, scoring_routes

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get('FLASK_SECRET_KEY') or secrets.token_hex(32),
                  TEMPLATES_AUTO_RELOAD=True,
                  MAX_CONTENT_LENGTH=1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE='Lax')
configure_auth(app, lambda: runtime.get_db())
configure_user_routes(app, lambda: runtime.get_db())
register_hooks(app)
register_template_filters(app)
dashboard_routes.register_routes(app)
application_routes.register_routes(app)
scoring_routes.register_routes(app)
