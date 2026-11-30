"""Bounded read-only plain G-code preview. No commands are executed."""
import base64
import math
import struct
import tempfile
import zipfile
import zlib
from .model_preview import build_model
from .storage_metadata import MAX_ARCHIVE, METADATA_VERSION


def metadata():
    return dict(metadata_version=METADATA_VERSION,raw_gcode=True,filament_count=0,model='Reiner G-Code · Druckwege',profile='',plates=[dict(index=1,name='Druckwege',bed_label='',bed_type='',outside=False,preview=None,seconds=None,grams=None,nozzle='',model_id='',filaments=[],objects=[],warnings=[])])


def model(stream, info, cancel):
    # Reuse the exact bounded interpreter used for sliced 3MFs. Temporary ZIP
    # uses stored streaming bytes; it is never extracted or sent to a printer.
    with tempfile.TemporaryFile() as packed:
        with zipfile.ZipFile(packed,'w',compression=zipfile.ZIP_STORED) as archive:
            with archive.open('Metadata/plate_1.gcode','w') as target:
                total=0
                while True:
                    cancel();block=stream.read(65536)
                    if not block:break
                    total+=len(block)
                    if total>MAX_ARCHIVE:raise ValueError('G-Code-Vorschau unterstützt bis 128 MiB.')
                    target.write(block)
        packed.seek(0);result=build_model(packed,1,info,cancel)
    result['warnings'].append('Reiner G-Code: Material/Farbe und Druckerprofil nicht verifiziert; keine Druckfreigabe. Vorschau neutral eingefärbt, Linienbreite angenähert.')
    return result


def thumbnail(result,cancel):
    """Small derived isometric PNG, bounded sampling only for the 2D image."""
    width,height=400,280;pixels=bytearray(bytes((18,29,40))*(width*height))
    raw=base64.b64decode(result['positions']);count=len(raw)//24
    stride=max(1,math.ceil(count/12000));segments=[]
    def project(x,y,z):return (x-y)*.707,(x+y)*.354-z*.866
    for i in range(0,count,stride):
        if i%4096==0:cancel()
        v=struct.unpack_from('<6f',raw,i*24);segments.append((project(*v[:3]),project(*v[3:])))
    xs=[p[0] for seg in segments for p in seg];ys=[p[1] for seg in segments for p in seg]
    xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys);scale=min((width-32)/max(xmax-xmin,.001),(height-32)/max(ymax-ymin,.001))
    for i,(a,b) in enumerate(segments):
        if i%256==0:cancel()
        x0=(a[0]-(xmin+xmax)/2)*scale+width/2;y0=(a[1]-(ymin+ymax)/2)*scale+height/2
        x1=(b[0]-(xmin+xmax)/2)*scale+width/2;y1=(b[1]-(ymin+ymax)/2)*scale+height/2
        steps=max(1,math.ceil(max(abs(x1-x0),abs(y1-y0))))
        for step in range(steps+1):
            x=round(x0+(x1-x0)*step/steps);y=round(y0+(y1-y0)*step/steps)
            if 0<=x<width and 0<=y<height:pixels[(y*width+x)*3:(y*width+x)*3+3]=bytes((181,216,220))
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    rows=b''.join(b'\0'+pixels[y*width*3:(y+1)*width*3] for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
