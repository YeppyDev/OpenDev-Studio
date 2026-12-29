"""Single-user, local project review with one explicit write target per task."""
from collections import deque
import difflib
import json
import os
from pathlib import Path
import secrets
import stat
import subprocess
import sys
import tempfile
import threading

TYPES = set('py js jsx ts tsx css html cpp c h hpp cs java go rs lua gd rb sh sql md txt json toml yaml yml ini usf ush vue swift kt'.split())
SKIP = set('node_modules binaries saved intermediate deriveddatacache dist build target __pycache__ venv vendor'.split())
LIMIT = 64000
LOCK = threading.Lock()
SESSION = secrets.token_urlsafe(24)
current = None


def valid(name):
    return (name and not name.startswith('.') and not name.endswith((' ', '.'))
            and not any(c in name for c in '/\\:*?"<>|')
            and name.isprintable() and not name.lower() in SKIP
            and not getattr(os.path, 'isreserved', lambda n: Path(n).is_reserved())(name))


def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(), 'st_file_attributes', 0) & 1024)


def read(p):
    if not p.exists():
        return None
    if not p.is_file() or p.stat().st_nlink != 1 or p.stat().st_size > LIMIT:
        raise ValueError('Select a regular text file up to 64 KB.')
    data = p.read_bytes()
    if b'\x00' in data:
        raise ValueError('Binary files are unsupported.')
    return data.decode('utf-8')


def diff(name, before, after):
    lines = difflib.unified_diff((before or '').splitlines(True), after.splitlines(True),
                                 name if before is not None else '/dev/null', name)
    return ''.join(line if line.endswith('\n') else line+'\n[no final newline]\n' for line in lines)


def write(p, value, previous):
    if value is None:
        if read(p) != previous:
            raise ValueError('File changed. Undo cancelled.')
        p.unlink()
        return
    if previous is None:
        with p.open('xb') as f:
            f.write(value.encode())
        return
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(value.encode())
            f.close()
            tmp.chmod(stat.S_IMODE(p.stat().st_mode))
            if read(p) != previous:
                raise ValueError('File changed. Review again.')
            os.replace(tmp, p)
        finally:
            f.close()
            tmp.unlink(missing_ok=True)


class Project:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir() or self.root == self.root.parent:
            raise ValueError('Choose a project folder, not a whole drive.')
        self.key = secrets.token_hex(16)
        self.history = deque(maxlen=20)
        self.pending = None

    def path(self, name):
        parts = name.split('/')
        if (not all(valid(part) for part in parts) or
                parts[-1].split('.')[-1].lower() not in TYPES or '.' not in parts[-1] or
                any(word in parts[-1].lower() for word in ('credential', 'secret', 'private_key'))):
            raise ValueError('Unsupported file name or extension.')
        p = self.root
        for i, part in enumerate(parts):
            p = p / part
            if p.is_symlink() or (p.exists() and linked(p)):
                raise ValueError('Linked paths are excluded.')
            if i < len(parts)-1 and not p.is_dir():
                raise ValueError('Choose an existing directory.')
        if not p.resolve().is_relative_to(self.root):
            raise ValueError('Outside project.')
        return p

    def git(self, *args):
        if not (self.root/'.git').exists():
            return None
        try:
            return subprocess.run(['git','--no-optional-locks','-c','core.fsmonitor=false',*args],
                                  cwd=self.root, capture_output=True, timeout=4, check=True).stdout
        except (OSError, subprocess.SubprocessError):
            return None

    def info(self):
        files = []
        for base, dirs, names in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if valid(d) and not linked(Path(base)/d))
            for file in sorted(names):
                name = (Path(base)/file).relative_to(self.root).as_posix()
                try:
                    p = self.path(name)
                    if p.is_file() and p.stat().st_size <= LIMIT:
                        files.append(name)
                except (OSError, ValueError):
                    continue
                if len(files) >= 3000:
                    break
            if len(files) >= 3000:
                break
        branch = self.git('rev-parse','--abbrev-ref','HEAD')
        return dict(key=self.key, root=str(self.root), files=sorted(files),
                    branch=branch.decode(errors='replace').strip() if branch else '',
                    undo=self.history[-1][0] if self.history else '')

    def inspect(self, name):
        content = read(self.path(name))
        ref = ':./'+name
        size = self.git('cat-file','-s',ref)
        base = self.git('cat-file','blob',ref) if size and int(size)<=LIMIT else None
        return dict(content=content, indexDiff=None if base is None else
                    diff(name,base.decode(errors='replace'),content or ''))

    def review(self, name, before, after):
        if read(self.path(name)) != before:
            raise ValueError('File changed on disk. Reload it before reviewing.')
        if not isinstance(after,str) or '\x00' in after or len(after.encode())>LIMIT:
            raise ValueError('Expected UTF-8 text up to 64 KB.')
        if before and '\r\n' in before and '\n' not in before.replace('\r\n',''):
            after = after.replace('\r\n','\n').replace('\n','\r\n')
        if before and before.startswith('\ufeff') and not after.startswith('\ufeff'):
            after = '\ufeff'+after
        if before == after:
            raise ValueError('No changes.')
        token = secrets.token_hex(16)
        self.pending = (token, name, before, after)
        return dict(token=token, diff=diff(name,before,after) or 'Create empty file')

    def apply(self, token):
        if not self.pending or self.pending[0] != token:
            raise ValueError('Review this change again.')
        _, name, before, after = self.pending
        p = self.path(name)
        if read(p) != before:
            raise ValueError('File changed after review. Nothing written.')
        write(p, after, before)
        self.pending = None
        self.history.append((name,before,after))
        return dict(undo=name)

    def undo(self, name):
        if not self.history or self.history[-1][0] != name:
            raise ValueError('Undo history changed.')
        _, before, after = self.history[-1]
        p = self.path(name)
        if read(p) != after:
            raise ValueError('Newer edits found. Undo cancelled.')
        write(p,before,after)
        self.history.pop()
        self.pending = None
        return dict(undo=self.history[-1][0] if self.history else '')


def windows_folder():
    """Use a Windows shell picker without a Tk dependency."""
    import ctypes as c
    from ctypes import wintypes as w

    class BrowseInfo(c.Structure):
        _fields_ = [('owner', w.HWND), ('root', c.c_void_p), ('display', w.LPWSTR),
                    ('title', w.LPCWSTR), ('flags', w.UINT), ('callback', c.c_void_p),
                    ('param', w.LPARAM), ('image', c.c_int)]

    shell = c.windll.shell32
    ole = c.windll.ole32
    shell.SHBrowseForFolderW.argtypes = [c.POINTER(BrowseInfo)]
    shell.SHBrowseForFolderW.restype = c.c_void_p
    shell.SHGetPathFromIDListW.argtypes = [c.c_void_p, w.LPWSTR]
    ole.CoTaskMemFree.argtypes = [c.c_void_p]
    if ole.OleInitialize(None) < 0:
        raise ValueError('Windows folder picker unavailable.')
    try:
        info = BrowseInfo()
        info.title = 'Open a trusted project folder'
        info.flags = 0x51  # filesystem directories, edit box, modern dialog
        item = shell.SHBrowseForFolderW(c.byref(info))
        if not item:
            return ''
        try:
            path = c.create_unicode_buffer(260)
            if not shell.SHGetPathFromIDListW(item, path):
                raise ValueError('Select a local folder with a shorter path.')
            return path.value
        finally:
            ole.CoTaskMemFree(item)
    finally:
        ole.OleUninitialize()


def pick():
    if sys.platform == 'win32':
        return windows_folder()
    script = """import tkinter as tk, json
from tkinter import filedialog
root=tk.Tk()
root.withdraw()
root.attributes('-topmost', True)
print(json.dumps(filedialog.askdirectory(parent=root, mustexist=True, title='Open trusted project')))
root.destroy()"""
    try:
        return json.loads(subprocess.check_output([sys.executable,'-c',script],timeout=180))
    except (OSError, subprocess.SubprocessError):
        raise ValueError('Folder picker unavailable. Start with python studio.py --project "folder" instead.')


def dispatch(data):
    global current
    with LOCK:
        op = data['op']
        if op == 'open':
            folder = pick()
            if not folder:
                return {'cancelled': True}
            current = Project(folder)
        if op in ('open','info'):
            return current.info() if current else {}
        if not current or current.key != data['key']:
            raise ValueError('Project changed. Refresh this tab.')
        if op == 'close':
            current = None
            return {}
        if op == 'inspect':
            return current.inspect(data['name'])
        if op == 'review':
            return current.review(data['name'], data['before'], data['after'])
        if op == 'apply':
            return current.apply(data['token'])
        if op == 'undo':
            return current.undo(data['name'])
        raise ValueError('Unknown operation.')
