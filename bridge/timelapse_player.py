"""Stream browser video without persisting an archive copy."""
from contextlib import ExitStack, closing
from dataclasses import dataclass, field
import hashlib
import os
import secrets
from select import select
import subprocess
import tempfile
import threading
import time
from typing import BinaryIO

from flask import jsonify, request, send_file, url_for

MAX_VIDEO_BYTES = 1024 ** 3
TRANSFER_LIMIT = 30 * 60
CONVERSION_LIMIT = 10 * 60
PLAYER_LIFETIME = 30 * 60


@dataclass
class Playback:
    total: int
    cancelled: threading.Event = field(default_factory=threading.Event)
    received: int = 0
    phase: str = 'loading'
    error: str = ''
    file: BinaryIO | None = None
    stream_file: BinaryIO | None = None
    expiry: threading.Timer | None = None
    progressive_avi: bool = False


def avi_command(source, output, progressive=False):
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
           '-threads', '2', '-f', 'avi', '-i', source,
           '-map', '0:v:0', '-map', '0:a:0?', '-c:a', 'aac', '-c:v', 'libx264', '-threads', '2',
           '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
           '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2']
    if progressive:
        cmd += ['-tune', 'zerolatency', '-force_key_frames', 'expr:gte(t,n_forced*0.5)',
                '-flush_packets', '1', '-movflags', '+empty_moov+frag_keyframe+default_base_moof']
    else:
        cmd += ['-movflags', '+faststart']
    return cmd + ['-f', 'mp4', output]


def start_encoder(cmd, **kwargs):
    try:
        return subprocess.Popen(cmd, stderr=subprocess.DEVNULL, **kwargs)
    except FileNotFoundError as exc:
        raise ValueError('AVI-Wiedergabe benötigt FFmpeg auf der Bridge.') from exc


def check_encoding(output, cancelled, deadline):
    if cancelled.is_set():
        raise InterruptedError
    if time.monotonic() >= deadline or os.fstat(output.fileno()).st_size > MAX_VIDEO_BYTES:
        raise ValueError('Die AVI-Aufbereitung hat ihr Zeit- oder Dateigrößenlimit erreicht.')


def finish_encoding(process, output, cancelled):
    deadline = time.monotonic() + CONVERSION_LIMIT
    while process.poll() is None:
        check_encoding(output, cancelled, deadline)
        cancelled.wait(.1)
    if process.returncode or not 0 < os.fstat(output.fileno()).st_size <= MAX_VIDEO_BYTES:
        raise ValueError('Dieses AVI konnte nicht für den Browser aufbereitet werden.')


def encode_local(source, output, cancelled, remux=False):
    source_fd, output_fd = source.fileno(), output.fileno()
    input_path, output_path = f'/proc/self/fd/{source_fd}', f'/proc/self/fd/{output_fd}'
    if remux:
        cmd = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', input_path,
               '-c', 'copy', '-movflags', '+faststart', '-f', 'mp4', output_path]
    else:
        cmd = avi_command(input_path, output_path)
    with start_encoder(cmd, pass_fds=(source_fd, output_fd), stdout=subprocess.DEVNULL) as process:
        try:
            finish_encoding(process, output, cancelled)
        finally:
            if process.poll() is None:
                process.kill()


def stream_avi(blocks, output, cancelled, deadline):
    cmd = avi_command('pipe:0', 'pipe:1', progressive=True)
    with start_encoder(cmd, stdin=subprocess.PIPE, stdout=output, bufsize=0) as process:
        try:
            descriptor = process.stdin.fileno()
            os.set_blocking(descriptor, False)
            for block in blocks:
                pending = memoryview(block)
                while pending:
                    check_encoding(output, cancelled, deadline)
                    if select([], [descriptor], [], .1)[1]:
                        pending = pending[os.write(descriptor, pending):]
            process.stdin.close()
            finish_encoding(process, output, cancelled)
        finally:
            if process.poll() is None:
                process.kill()


class GrowingVideo:
    def __init__(self, video, job, lock):
        self.video, self.job, self.lock = video, job, lock
        self.seek, self.tell, self.seekable = video.seek, video.tell, video.seekable
        self.close = video.close

    def read(self, size):
        while True:
            with self.lock:
                phase = self.job.phase
            if self.job.cancelled.is_set() or phase == 'error':
                return b''
            block = self.video.read(size)
            if block or phase == 'ready':
                return block
            self.job.cancelled.wait(.1)


def register_timelapse_player(app, archive, download_entry, open_download):
    lock = threading.Lock()
    jobs = {}

    def release(ticket):
        with lock:
            job = jobs.get(ticket)
            if job:
                job.cancelled.set()
                if job.expiry:
                    jobs.pop(ticket)
                    job.expiry.cancel()
                if job.file:
                    job.file.close()
                if job.stream_file:
                    job.stream_file.close()

    def publish(job, output, phase):
        with lock:
            if not job.cancelled.is_set():
                video = open(f'/proc/self/fd/{output.fileno()}', 'rb')
                if phase == 'streaming' and job.progressive_avi:
                    job.stream_file = video
                else:
                    if job.file is not None:
                        job.file.close()
                    job.file = video
                job.phase = phase

    def track_blocks(job, chunks, deadline):
        for block in chunks:
            if job.cancelled.is_set():
                raise InterruptedError
            with lock:
                if time.monotonic() >= deadline or job.received + len(block) > job.total:
                    raise ValueError('Das Video wurde geändert oder konnte nicht rechtzeitig gelesen werden.')
                job.received += len(block)
            yield block
        if job.received != job.total:
            raise ValueError('Das Video wurde nicht vollständig und unverändert gelesen.')

    def prepare_archive(job, archive_id, entry, files, deadline):
        source = files.enter_context(tempfile.TemporaryFile())
        digest = hashlib.sha256()
        with archive.opened(archive_id) as archived:
            for block in track_blocks(job, iter(lambda: archived.read(65536), b''), deadline):
                source.write(block)
                digest.update(block)
        if digest.hexdigest() != entry['sha256']:
            raise ValueError('Das Video wurde nicht vollständig und unverändert gelesen.')
        source.flush()
        with lock:
            job.phase = 'converting'
        output = files.enter_context(tempfile.TemporaryFile())
        encode_local(source, output, job.cancelled)
        return output

    def prepare(ticket, job, entry, archive_id):
        deadline = time.monotonic() + TRANSFER_LIMIT
        try:
            with ExitStack() as files:
                if archive_id:
                    output = prepare_archive(job, archive_id, entry, files, deadline)
                else:
                    output = files.enter_context(tempfile.TemporaryFile(buffering=0))
                    with ExitStack() as transfer:
                        chunks = open_download(entry, True, transfer)
                        def input_blocks():
                            try:
                                yield from track_blocks(job, chunks, deadline)
                            finally:
                                transfer.close()
                        with closing(input_blocks()) as blocks:
                            publish(job, output, 'streaming')
                            if job.progressive_avi:
                                stream_avi(blocks, output, job.cancelled, deadline)
                            else:
                                for block in blocks:
                                    output.write(block)
                    if job.progressive_avi:
                        seekable = files.enter_context(tempfile.TemporaryFile())
                        encode_local(output, seekable, job.cancelled, remux=True)
                        output = seekable
                publish(job, output, 'ready')
        except InterruptedError:
            return
        except ValueError as exc:
            with lock:
                job.phase, job.error = 'error', str(exc)
        except Exception:
            with lock:
                job.phase, job.error = 'error', 'Das Video konnte nicht gelesen oder für den Player vorbereitet werden.'
        finally:
            with lock:
                if job.cancelled.is_set():
                    jobs.pop(ticket, None)
                else:
                    job.expiry = threading.Timer(PLAYER_LIFETIME, release, args=(ticket,))
                    job.expiry.daemon = True
                    job.expiry.start()

    @app.post('/storage/timelapse/prepare')
    def prepare_timelapse():
        archive_id = request.form.get('id')
        try:
            if archive_id:
                entry = archive.entry(archive_id)
                if entry['kind'] != 'video' or not entry['name'].lower().endswith('.avi'):
                    raise ValueError('Bitte ein archiviertes AVI auswählen.')
            else:
                entry, video = download_entry(request.form.get('file'))
                if not video:
                    raise ValueError('Bitte ein Timelapse-Video auswählen.')
            if not 0 < entry['size'] <= MAX_VIDEO_BYTES:
                raise ValueError('Der Player unterstützt Videos bis 1 GiB. Das Original kann separat heruntergeladen werden.')
        except (ValueError, TypeError, OSError) as exc:
            message = str(exc) if isinstance(exc, ValueError) else 'Video nicht verfügbar.'
            return jsonify(error=message), 400

        with lock:
            if len(jobs) >= 2:
                return jsonify(error='Bereits zwei Videos sind im Player geöffnet. Bitte eines schließen und erneut versuchen.'), 409
            ticket = secrets.token_urlsafe(24)
            job = jobs[ticket] = Playback(entry['size'], progressive_avi=not archive_id and entry['name'].lower().endswith('.avi'))
            try:
                threading.Thread(target=prepare, args=(ticket, job, entry, archive_id), daemon=True).start()
            except RuntimeError:
                jobs.pop(ticket)
                return jsonify(error='Die Videovorschau konnte nicht gestartet werden.'), 503
        return jsonify(ticket=ticket), 202

    @app.get('/storage/timelapse/status/<ticket>')
    def timelapse_status(ticket):
        with lock:
            job = jobs.get(ticket)
            if not job or job.cancelled.is_set():
                return jsonify(error='Die Videovorschau ist abgelaufen. Bitte erneut öffnen.'), 404
            playable = job.phase in ('streaming', 'ready')
            live = job.phase == 'streaming' and job.progressive_avi
            media_url = url_for('timelapse_media', ticket=ticket, live='1' if live else None) if playable else None
            return jsonify(phase=job.phase, received=job.received, total=job.total, error=job.error,
                           seekable=playable and not live, url=media_url), 200, {'Cache-Control': 'no-store'}

    @app.post('/storage/timelapse/close/<ticket>')
    def close_timelapse(ticket):
        release(ticket)
        return '', 204

    @app.get('/storage/timelapse/media/<ticket>')
    def timelapse_media(ticket):
        with ExitStack() as cleanup:
            with lock:
                job = jobs.get(ticket)
                if not job or job.cancelled.is_set() or job.phase not in ('streaming', 'ready'):
                    return jsonify(error='Videovorschau nicht verfügbar.'), 404
                live = request.args.get('live') == '1'
                source = job.stream_file if live else job.file
                if source is None:
                    return jsonify(error='Videovorschau nicht verfügbar.'), 404
                ready = job.phase == 'ready'
                video = cleanup.enter_context(open(f'/proc/self/fd/{source.fileno()}', 'rb', buffering=0))
                size = None if live else os.fstat(video.fileno()).st_size if ready else job.total
            if not ready:
                video = GrowingVideo(video, job, lock)
            response = send_file(video, mimetype='video/mp4', conditional=False)
            if size is not None:
                response.content_length = size
                response.make_conditional(request.environ, accept_ranges=True, complete_length=size)
            response.headers.update({'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff',
                                     'X-Accel-Buffering': 'no'})
            response.direct_passthrough = False
            response.call_on_close(cleanup.pop_all().close)
            return response
