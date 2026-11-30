"""Exercise the real FTPS adapter without importing the database-backed app."""
import ast,ftplib,io,socket,ssl
from pathlib import Path
import pytest


def adapter():
    source=ast.parse(Path('bridge/bridge.py').read_text())
    node=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=='ImplicitFTP_TLS')
    namespace=dict(ftplib=ftplib,ssl=ssl,socket=socket)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'adapter','exec'),namespace)
    return namespace['ImplicitFTP_TLS']()


@pytest.mark.parametrize('failure',[False,True])
def test_tls_upload_closes_channel_before_ack_and_never_unwraps(failure):
    ftp=adapter();events=[];sent=bytearray();progress=[]
    class Data:
        def settimeout(self,value):events.append(('data-timeout',value))
        def sendall(self,block):
            if failure:raise TimeoutError('synthetic write timeout')
            assert len(block)<=16384;sent.extend(block)
        def close(self):events.append('close')
        def unwrap(self):raise AssertionError('A1 upload must not wait for TLS unwrap')
    class Control:
        def gettimeout(self):return 15
        def settimeout(self,value):events.append(('control-timeout',value))
    ftp.sock=Control();ftp.timeout=15;ftp.voidcmd=lambda cmd:events.append(cmd)
    ftp.transfercmd=lambda cmd,rest:(events.append(cmd),Data())[1]
    def response():assert 'close' in events;events.append('ack');return '226 Transfer complete'
    ftp.voidresp=response
    if failure:
        with pytest.raises(TimeoutError):ftp.storbinary('STOR /unique.part',io.BytesIO(b'x'*70000),65536,progress.append)
        assert 'ack' not in events and 'close' in events
    else:
        assert ftp.storbinary('STOR /unique.part',io.BytesIO(b'x'*70000),65536,progress.append).startswith('226')
        assert len(sent)==70000 and b''.join(progress)==sent
        assert events.index('close')<events.index('ack')
        assert events[-1]==('control-timeout',15)
