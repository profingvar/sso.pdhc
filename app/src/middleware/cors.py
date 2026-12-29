"""CORS configuration — allows origins from config for cross-origin SSO.

DEBT-48: credentialed CORS (``Access-Control-Allow-Credentials``) applies to
``/api/*`` ONLY. It used to cover every path, so an allowed origin could read
SSO's HTML pages — and the CSRF tokens in them — with the user's cookie.
``/fhir/*`` (capability statement) stays cross-origin readable, without
credentials. HTML pages get no CORS headers at all. ``/api/health`` sets its
own header for www.pdhc.se in app.py.
"""
from flask_cors import CORS


def init_cors(app):
    """Initialise CORS with allowed origins from config."""
    origins = app.config.get('ALLOWED_ORIGINS', ['http://localhost:9000'])
    CORS(app, resources={
        r'/api/*': {'origins': origins, 'supports_credentials': True},
        r'/fhir/*': {'origins': origins, 'supports_credentials': False},
    })
