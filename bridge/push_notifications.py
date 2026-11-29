"""Opt-in browser Web Push, isolated from printer and inventory transactions."""
from contextlib import contextmanager
import base64
import hashlib
import json
import os
import sqlite3
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from flask import jsonify, request, session


def validate_subscription(value):
    if not isinstance(value,dict):raise ValueError('Ungültiges Benachrichtigungsabo.')
    endpoint=value.get('endpoint','')
    if not isinstance(endpoint,str) or len(endpoint)>4096:raise ValueError('Ungültiges Push-Ziel.')
    url=urlsplit(endpoint)
    hosts=('fcm.googleapis.com','updates.push.services.mozilla.com','web.push.apple.com')
    if url.scheme!='https' or url.hostname not in hosts or url.port not in (None,443) or url.username or url.password or url.fragment:
        raise ValueError('Dieser Push-Dienst wird nicht unterstützt.')
    keys=value.get('keys',{})
    try:
        auth=base64.urlsafe_b64decode(keys['auth']+'='*((-len(keys['auth']))%4))
        public=base64.urlsafe_b64decode(keys['p256dh']+'='*((-len(keys['p256dh']))%4))
        from cryptography.hazmat.primitives.asymmetric import ec
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),public)
        if len(auth)!=16:raise ValueError()
    except (KeyError,TypeError,ValueError):raise ValueError('Ungültige Push-Schlüssel.')
    return dict(endpoint=endpoint,keys=dict(auth=keys['auth'],p256dh=keys['p256dh']))


class PushNotifications:
    def __init__(self,directory,sender=None,clock=time.time):
        self.directory=Path(directory);self.path=self.directory/'web-push.sqlite3';self.key=self.directory/'web-push-private.pem'
        self.clock=clock;self.lock=threading.RLock();self.wakeup=threading.Event();self.sender=sender

    @contextmanager
    def db(self):
        self.directory.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path,timeout=10);db.row_factory=sqlite3.Row
        os.chmod(self.path,0o600)
        db.executescript('''CREATE TABLE IF NOT EXISTS subscriptions (id TEXT PRIMARY KEY, owner TEXT NOT NULL, data TEXT NOT NULL, since REAL NOT NULL, enabled INTEGER NOT NULL, result TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS events (job TEXT PRIMARY KEY, at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS deliveries (job TEXT, subscription TEXT, PRIMARY KEY(job,subscription));''')
        try:
            with db:yield db
        finally:db.close()

    def public_key(self):
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        with self.lock:
            self.directory.mkdir(parents=True,exist_ok=True)
            if not self.key.exists():
                key=ec.generate_private_key(ec.SECP256R1())
                raw=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
                fd=os.open(self.key,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,'wb') as f:f.write(raw)
            key=serialization.load_pem_private_key(self.key.read_bytes(),password=None)
        public=key.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
        return base64.urlsafe_b64encode(public).decode().rstrip('=')

    def subscribe(self,owner,data):
        data=validate_subscription(data);ident=hashlib.sha256(data['endpoint'].encode()).hexdigest()
        with self.lock,self.db() as db:
            old=db.execute('SELECT * FROM subscriptions WHERE id=?',(ident,)).fetchone()
            if old and old['owner']!=owner and json.loads(old['data'])!=data:raise ValueError('Abo gehört zu einer anderen Sitzung. Im Browser abmelden und neu aktivieren.')
            if not old and db.execute('SELECT count(*) FROM subscriptions WHERE enabled=1').fetchone()[0]>=100:raise ValueError('Zu viele aktive Geräte-Abos.')
            db.execute('INSERT INTO subscriptions(id,owner,data,since,enabled) VALUES (?,?,?,?,1) ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,data=excluded.data,since=excluded.since,enabled=1,result=\'\'',(ident,owner,json.dumps(data),self.clock()))
        return ident

    def disable(self,owner,ident):
        with self.lock,self.db() as db:db.execute('UPDATE subscriptions SET enabled=0 WHERE id=? AND owner=?',(ident,owner))

    def finished(self,job):
        with self.lock,self.db() as db:db.execute('INSERT OR IGNORE INTO events(job,at) VALUES (?,?)',(job,self.clock()))
        self.wakeup.set()

    def send(self,subscription,payload):
        if self.sender:return self.sender(subscription,payload)
        from pywebpush import webpush
        return webpush(subscription_info=subscription,data=json.dumps(payload),vapid_private_key=str(self.key),vapid_claims={'sub':os.environ['WEB_PUSH_SUBJECT'].rstrip('/')},ttl=3600,timeout=10)

    def poll(self):
        # Claim before network I/O: never resend an uncertain delivery after restart.
        with self.lock,self.db() as db:
            rows=db.execute('SELECT e.job,s.id FROM events e JOIN subscriptions s ON s.enabled=1 AND s.since<=e.at LEFT JOIN deliveries d ON d.job=e.job AND d.subscription=s.id WHERE d.job IS NULL AND e.at>? LIMIT 100',(self.clock()-3600,)).fetchall()
            claimed=[]
            for row in rows:
                result=db.execute('INSERT OR IGNORE INTO deliveries VALUES (?,?)',(row['job'],row['id']))
                if result.rowcount:claimed.append((row['job'],row['id']))
            db.execute('DELETE FROM events WHERE at<?',(self.clock()-86400*7,))
            db.execute('DELETE FROM deliveries WHERE job NOT IN (SELECT job FROM events)')
        for job,ident in claimed:
            # Recheck opt-out immediately before dispatch; never log private endpoints.
            with self.lock,self.db() as db:sub=db.execute('SELECT * FROM subscriptions WHERE id=? AND enabled=1',(ident,)).fetchone()
            if not sub:continue
            try:
                self.send(json.loads(sub['data']),dict(title='Druck fertig',body='Der Drucker hat den erfolgreichen Druckabschluss bestätigt. Verbrauchsbuchung ggf. noch offen.',tag='print-'+job,url='/pwa/#start'))
                message='Push-Dienst hat die Nachricht angenommen.';expired=False
            except Exception as exc:
                response=getattr(exc,'response',None);expired=response is not None and response.status_code in (404,410)
                message='Abo abgelaufen. Bitte erneut aktivieren.' if expired else 'Versand nicht bestätigt. Keine automatische Wiederholung.'
            with self.lock,self.db() as db:db.execute('UPDATE subscriptions SET result=?,enabled=CASE WHEN ? THEN 0 ELSE enabled END WHERE id=?',(message,expired,ident))


def register_push(app,service):
    def owner():return hashlib.sha256(session['csrf_token'].encode()).hexdigest()

    @app.get('/pwa/api/notifications')
    def push_config():
        import secrets
        session.setdefault('csrf_token',secrets.token_urlsafe(32))
        with service.lock,service.db() as db:
            row=db.execute('SELECT id,enabled,result FROM subscriptions WHERE owner=? AND id=?',(owner(),request.args.get('id',''))).fetchone()
        return jsonify(configured=bool(os.getenv('WEB_PUSH_SUBJECT')),public_key=service.public_key(),subscription=dict(row) if row else None)

    @app.post('/pwa/notifications/subscribe')
    def subscribe():
        try:
            if not os.getenv('WEB_PUSH_SUBJECT'):raise ValueError('Push-Versand ist auf dem Server noch nicht eingerichtet.')
            if len(request.form.get('subscription',''))>8192:raise ValueError('Abo zu groß.')
            ident=service.subscribe(owner(),json.loads(request.form['subscription']))
            return jsonify(id=ident,message='Druckende-Benachrichtigungen für dieses Gerät aktiviert.')
        except (ValueError,KeyError) as exc:return jsonify(error=str(exc)),400

    @app.post('/pwa/notifications/disable')
    def disable():
        service.disable(owner(),request.form.get('id',''));return jsonify(message='Benachrichtigungen für dieses Gerät deaktiviert.')
