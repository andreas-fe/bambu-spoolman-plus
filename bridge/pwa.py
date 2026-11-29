"""Mobile shell; device commands always use the existing protected endpoints."""
import json
import secrets
from pathlib import Path
from flask import Response, jsonify, session, render_template_string
from .device_visuals import AMS_VISUAL


def register_pwa(app, snapshot, spools):
    root = Path(__file__).parent / 'pwa'

    @app.get('/pwa')
    @app.get('/pwa/')
    def mobile():
        session.setdefault('csrf_token', secrets.token_urlsafe(32))
        visual = render_template_string(AMS_VISUAL.split('<div class="ams-visual-caption">')[0] + '</div>')
        html = (root / 'index.html').read_text().replace('__AMS__', visual).replace('__CSRF__', json.dumps(session['csrf_token']))
        return Response(html, mimetype='text/html', headers={'Cache-Control': 'no-store'})

    @app.get('/pwa/api/context')
    def context():
        return jsonify(dict(snapshot(), spools=spools()))

    @app.get('/pwa/<name>')
    def asset(name):
        types = {'app.js':'application/javascript', 'style.css':'text/css',
                 'camera-stream.js':'application/javascript', 'spool-picker.js':'application/javascript', 'spool-picker.css':'text/css',
                 'manifest.webmanifest':'application/manifest+json', 'sw.js':'application/javascript', 'icon.svg':'image/svg+xml', 'icon-192.png':'image/png', 'icon-512.png':'image/png'}
        if name not in types:
            return Response('Nicht gefunden', status=404)
        return Response((root / name).read_bytes(), mimetype=types[name], headers={'Cache-Control':'no-cache'})
