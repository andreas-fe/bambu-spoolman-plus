"""In-process exclusion of all printer file operations and outlet switches."""
import threading


class OperationGate:
    def __init__(self):
        self.lock = threading.Lock()
        self.files = 0
        self.power = False
        self.on_file_end = lambda: None

    def enter(self, kind):
        with self.lock:
            if kind == 'file':
                if self.power:return False
                self.files += 1
            else:
                if self.power or self.files:return False
                self.power = True
            return True

    def leave(self, kind):
        with self.lock:
            if kind == 'file':self.files -= 1
            else:self.power = False
        if kind == 'file':self.on_file_end()


io_gate = OperationGate()


class FileLock:
    def __init__(self):self.lock = threading.Lock()
    def acquire(self, blocking=True, timeout=-1):
        acquired = self.lock.acquire(blocking, timeout) if timeout != -1 else self.lock.acquire(blocking)
        if not acquired:return False
        if not io_gate.enter('file'):
            self.lock.release();return False
        return True
    def release(self):
        io_gate.leave('file');self.lock.release()
    def locked(self):return self.lock.locked()
    def __enter__(self):
        if not self.acquire():raise RuntimeError('Geräteoperation läuft.')
        return self
    def __exit__(self,*args):self.release()


def file_operation(function):
    """Also serialize confirmed light writes against outlet switching."""
    from functools import wraps
    @wraps(function)
    def guarded(*args,**kwargs):
        if not io_gate.enter('file'):raise ConnectionError('Steckdosenaktion läuft.')
        try:return function(*args,**kwargs)
        finally:io_gate.leave('file')
    return guarded
