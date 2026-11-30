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
    return dict(metadata_version=METADATA_VERSION,raw_gcode=True,gcode_preview_version=2,filament_count=0,model='Reiner G-Code · Druckwege',profile='',plates=[dict(index=1,name='Druckwege',bed_label='',bed_type='',outside=False,preview=None,seconds=None,grams=None,nozzle='',model_id='',filaments=[],objects=[],warnings=[])])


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
    """Rasterize extrusion prisms using the same per-segment widths/heights as 3D."""
    from array import array
    width,height=400,280;pixels=bytearray(bytes((18,29,40))*(width*height));depth=array('f',[-float('inf')])*(width*height)
    raw=base64.b64decode(result['positions']);dimensions=base64.b64decode(result['dimensions']);count=len(raw)//24
    stride=max(1,math.ceil(count/12000));segments=[]
    def project(p):
        x,y,z=p;return (x-y)*.707,(x+y)*.354-z*.866,x+y+z
    for i in range(0,count,stride):
        if i%256==0:cancel()
        v=struct.unpack_from('<6f',raw,i*24);w,h=struct.unpack_from('<2f',dimensions,i*8)
        dx,dy=v[3]-v[0],v[4]-v[1];length=math.hypot(dx,dy)
        if length<1e-8:continue
        nx,ny=-dy/length*w/2,dx/length*w/2
        points=[]
        for x,y,z in (v[:3],v[3:]):
            points.extend(project((x+side*nx,y+side*ny,z+up*h/2)) for up in (-1,1) for side in (-1,1))
        segments.append(points)
    if not segments:raise ValueError('Keine darstellbaren Druckbahnen für Bildvorschau.')
    xs=[p[0] for seg in segments for p in seg];ys=[p[1] for seg in segments for p in seg]
    xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys);scale=min((width-32)/max(xmax-xmin,.001),(height-32)/max(ymax-ymin,.001))
    def face(points,color):
        low=max(0,math.floor(min(p[1] for p in points)));high=min(height-1,math.ceil(max(p[1] for p in points)))
        for y in range(low,high+1):
            scan=y+.5;cross=[]
            for a,b in zip(points,points[1:]+points[:1]):
                if min(a[1],b[1])<=scan<max(a[1],b[1]):
                    t=(scan-a[1])/(b[1]-a[1]);cross.append((a[0]+t*(b[0]-a[0]),a[2]+t*(b[2]-a[2])))
            if len(cross)<2:continue
            (left,dl),(right,dr)=min(cross),max(cross)
            for x in range(max(0,math.floor(left)),min(width-1,math.ceil(right))+1):
                t=max(0,min(1,(x+.5-left)/max(right-left,.001)));d=dl+t*(dr-dl);index=y*width+x
                if d>depth[index]:depth[index]=d;pixels[index*3:index*3+3]=color
    faces=((0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5),(0,2,3,1),(4,5,7,6))
    for i,points in enumerate(segments):
        if i%64==0:cancel()
        points=[((x-(xmin+xmax)/2)*scale+width/2,(y-(ymin+ymax)/2)*scale+height/2,d) for x,y,d in points]
        for f,color in zip(faces,((95,132,142),(210,229,232),(137,177,185),(160,197,203),(119,157,169),(148,187,195))):face([points[j] for j in f],bytes(color))
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    rows=b''.join(b'\0'+pixels[y*width*3:(y+1)*width*3] for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
