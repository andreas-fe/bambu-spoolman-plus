"""Bounded read-only plain G-code preview. No commands are executed."""
import tempfile
import zipfile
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
