import base64
from types import SimpleNamespace
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from bridge.push_notifications import PushNotifications,validate_subscription


def subscription():
    public=ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
    encode=lambda b:base64.urlsafe_b64encode(b).decode().rstrip('=')
    return dict(endpoint='https://fcm.googleapis.com/push/test-only',keys=dict(auth=encode(b'1234567890123456'),p256dh=encode(public)))


def test_push_opt_in_future_only_dedup_restart_and_opt_out(tmp_path):
    now=[1000];sent=[];service=PushNotifications(tmp_path,sender=lambda sub,msg:sent.append(msg),clock=lambda:now[0])
    service.finished('old');now[0]+=1
    ident=service.subscribe('owner',subscription());service.poll();assert not sent
    service.finished('new');service.finished('new');service.poll();assert len(sent)==1
    assert 'Dateiname' not in sent[0]['body'] and sent[0]['url']=='/pwa/#start'
    restarted=PushNotifications(tmp_path,sender=lambda *args:pytest.fail('duplicate'),clock=lambda:now[0]);restarted.poll()
    service.disable('other-owner',ident);service.finished('next');service.poll();assert len(sent)==2
    service.disable('owner',ident);service.finished('disabled');service.poll();assert len(sent)==2
    now[0]+=1;service.subscribe('owner',subscription());service.poll();assert len(sent)==2


@pytest.mark.parametrize('endpoint',['http://fcm.googleapis.com/a','https://127.0.0.1/a','https://fcm.googleapis.com.evil.test/a','https://user@fcm.googleapis.com/a','https://fcm.googleapis.com:8443/a','https://web.push.apple.com/a#fragment'])
def test_push_rejects_untrusted_targets(endpoint):
    data=subscription();data['endpoint']=endpoint
    with pytest.raises(ValueError):validate_subscription(data)


def test_push_key_persists_and_expired_subscription_is_disabled(tmp_path):
    class Expired(Exception):response=SimpleNamespace(status_code=410)
    calls=[]
    def send(*args):calls.append(1);raise Expired()
    service=PushNotifications(tmp_path,sender=send)
    key=service.public_key();assert len(base64.urlsafe_b64decode(key+'='))==65
    assert service.key.stat().st_mode&0o777==0o600
    assert PushNotifications(tmp_path).public_key()==key
    ident=service.subscribe('owner',subscription());service.finished('one');service.poll();service.finished('two');service.poll()
    assert len(calls)==1
    with service.db() as db:assert db.execute('SELECT enabled FROM subscriptions WHERE id=?',(ident,)).fetchone()[0]==0


def test_real_push_encryption_and_vapid_without_network(tmp_path,monkeypatch):
    import requests
    seen=[]
    def post(url,**kwargs):
        seen.append((url,kwargs))
        return SimpleNamespace(status_code=201,headers={},text='accepted')
    monkeypatch.setattr(requests,'post',post)
    monkeypatch.setenv('WEB_PUSH_SUBJECT','https://example.test/')
    service=PushNotifications(tmp_path);service.public_key()
    service.send(subscription(),{'title':'Druck fertig','body':'Test'})
    assert len(seen)==1
    assert b'Druck fertig' not in seen[0][1]['data']
    assert seen[0][1]['timeout']==10
    assert any(k.lower()=='authorization' for k in seen[0][1]['headers'])
