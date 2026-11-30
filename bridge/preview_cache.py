"""Persistent thumbnails, reconciled against verified source listings."""
import hashlib
import json
import sqlite3
import threading
import time
from pathlib import Path, PurePosixPath


class PreviewCache:
    def __init__(self,path=None,namespace=''):
        self.namespace=namespace
        self.owner=hashlib.sha256(namespace.encode()).hexdigest()
        self.lock=threading.Lock()
        if path:Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(str(path) if path else ':memory:',check_same_thread=False)
        if path:Path(path).chmod(0o600)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=NORMAL')  # Disposable images, never inventory data.
        self.db.execute('CREATE TABLE IF NOT EXISTS previews(key TEXT PRIMARY KEY,path_key TEXT,mime TEXT,data BLOB,created REAL,accessed REAL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS preview_locations(path_key TEXT PRIMARY KEY, owner TEXT NOT NULL, scope TEXT NOT NULL)')
        self.db.commit()
    def key(self,entry):return hashlib.sha256(json.dumps([self.namespace,entry],sort_keys=True).encode()).hexdigest()
    def path_key(self,entry):return hashlib.sha256((self.namespace+'|'+entry['path']).encode()).hexdigest()
    def image_key(self,entry):return self.key(dict(entry,thumbnail_version=4 if entry.get('name','').lower().endswith('.gcode') else 2))
    def contains(self,entry):
        with self.lock:
            return self.db.execute('SELECT 1 FROM previews WHERE key=?',(self.image_key(entry),)).fetchone() is not None

    def _remember_location(self,entry):
        path=entry['path']
        scope='/nas-archive' if path.startswith('/nas-archive/') else str(PurePosixPath(path).parent)
        self.db.execute('INSERT OR IGNORE INTO preview_locations VALUES (?,?,?)',(self.path_key(entry),self.owner,scope))

    def get(self,entry):
        with self.lock:
            row=self.db.execute('SELECT data,mime FROM previews WHERE key=?',(self.image_key(entry),)).fetchone()
            if row:
                self._remember_location(entry)
                self.db.commit()
            return (bytes(row[0]),row[1]) if row else None

    def put(self,entry,data,mime):
        if len(data)>2*1024*1024:return
        with self.lock, self.db:
            now=time.time()
            self.db.execute('DELETE FROM previews WHERE path_key=? AND key!=?',(self.path_key(entry),self.image_key(entry)))
            self.db.execute('INSERT OR REPLACE INTO previews VALUES (?,?,?,?,?,?)',(self.image_key(entry),self.path_key(entry),mime,data,now,now))
            self._remember_location(entry)

    def tracked_scopes(self):
        with self.lock:
            return {row[0] for row in self.db.execute('SELECT DISTINCT scope FROM preview_locations WHERE owner=?',(self.owner,))}

    def prune_missing(self,scope,entries):
        """Only call with a complete, successful listing for this scope."""
        present={self.path_key(entry) for entry in entries}
        with self.lock, self.db:
            tracked=self.db.execute('SELECT path_key FROM preview_locations WHERE owner=? AND scope=?',(self.owner,scope))
            missing=[(key,) for key, in tracked if key not in present]
            self.db.executemany('DELETE FROM previews WHERE path_key=?',missing)
            self.db.executemany('DELETE FROM preview_locations WHERE path_key=?',missing)

    def remove(self,entry):
        with self.lock:
            self.db.execute('DELETE FROM previews WHERE path_key=?',(self.path_key(entry),))
            self.db.execute('DELETE FROM preview_locations WHERE path_key=?',(self.path_key(entry),))
            if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='storage_models'").fetchone():self.db.execute('DELETE FROM storage_models WHERE path_key=?',(self.path_key(entry),))
            self.db.commit()
    def clear(self):
        with self.lock:
            self.db.execute('DELETE FROM previews')
            self.db.execute('DELETE FROM preview_locations')
            if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='storage_models'").fetchone():self.db.execute('DELETE FROM storage_models')
            self.db.commit();self.db.execute('VACUUM')
