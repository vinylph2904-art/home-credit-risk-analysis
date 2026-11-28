import os

os.environ['HC_RESEARCH_SNAPSHOT'] = '1'
if not os.environ.get('FLASK_SECRET_KEY'):
    raise RuntimeError('Set FLASK_SECRET_KEY for the preview deployment')

from web.app import app

app.config['SESSION_COOKIE_SECURE'] = os.environ.get('VERCEL') == '1'
