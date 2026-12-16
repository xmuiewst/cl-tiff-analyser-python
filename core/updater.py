from __future__ import annotations

import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPOSITORY = 'xmuiewst/cl-tiff-analyser-install'
RELEASES_API = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
RELEASES_PAGE = f'https://github.com/{REPOSITORY}/releases/latest'
ASSET_NAME = 'cl_tiff_analyser_setup.exe'
LEGACY_ASSET_NAMES = ('odemis_tiff_analyser_setup.exe',)
NOTES_ASSET = 'RELEASE_NOTES.md'
NOTES_LIMIT = 6000
USER_AGENT = 'CL-Analyser'

SNOOZE_OPTIONS = (('day', 1, 'one day'), ('week', 7, 'one week'), ('month', 30, 'one month'))


def settings_path() -> Path:
    base = os.environ.get('APPDATA') or str(Path.home())
    current = Path(base) / 'CL-Analyser' / 'settings.json'
    legacy = Path(base) / 'ODEMIS-Analyser' / 'settings.json'
    if not current.exists() and legacy.exists():
        try:
            current.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(legacy, current)
        except Exception:
            pass
    return current


def load_settings() -> dict:
    path = settings_path()
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    from core import settings
    for key, value in data.items():
        settings.write_section(key, value)


_SSL_CONTEXT = None


def _ssl_context():
    """conda OpenSSL points at a missing cafile; borrow the Windows store."""
    global _SSL_CONTEXT
    if _SSL_CONTEXT is None:
        context = ssl.create_default_context()
        try:
            context.load_default_certs()
        except Exception:
            pass
        _SSL_CONTEXT = context
    return _SSL_CONTEXT


def parse_version(text: str) -> tuple:
    numbers = re.findall(r'\d+', text or '')
    return tuple(int(n) for n in numbers[:3]) if numbers else ()


def latest_release(timeout: float = 8.0) -> dict | None:
    request = urllib.request.Request(
        RELEASES_API,
        headers={'User-Agent': USER_AGENT, 'Accept': 'application/vnd.github+json'},
    )
    with urllib.request.urlopen(request, timeout=timeout,
                                context=_ssl_context()) as response:
        return json.load(response)


def release_notes(tag: str, timeout: float = 8.0) -> str:
    """Fetch the notes asset attached to a release - no GitHub API quota."""
    if not tag:
        return ''
    url = (f'https://github.com/{REPOSITORY}/releases/download/'
           f'{tag}/{NOTES_ASSET}')
    request = urllib.request.Request(
        url, headers={'User-Agent': USER_AGENT, 'Accept': '*/*'})
    try:
        with urllib.request.urlopen(request, timeout=timeout,
                                    context=_ssl_context()) as response:
            return response.read().decode('utf-8', 'replace')
    except Exception:
        return ''

def find_asset(release: dict) -> str | None:
    """Prefer the known installer name, then fall back to any exe or zip."""
    assets = release.get('assets') or []
    for asset in assets:
        if asset.get('name') == ASSET_NAME:
            return asset.get('browser_download_url')
    for asset in assets:
        name = (asset.get('name') or '').lower()
        if name.endswith('.exe') or name.endswith('.zip'):
            return asset.get('browser_download_url')
    return None


def latest_tag_by_redirect(timeout: float = 12.0, attempts: int = 3) -> str | None:
    """Read the tag from the /releases/latest redirect, sparing the API quota."""
    failure = None
    for index in range(attempts):
        try:
            request = urllib.request.Request(
                RELEASES_PAGE,
                method='HEAD',
                headers={'User-Agent': USER_AGENT},
            )
            with urllib.request.urlopen(request, timeout=timeout,
                                        context=_ssl_context()) as response:
                final = response.geturl()
            tail = final.rstrip('/').rsplit('/', 1)[-1]
            if tail:
                return tail
        except Exception as error:
            failure = error
            if index < attempts - 1:
                time.sleep(0.6 * (index + 1))
    if failure is not None:
        raise failure
    return None


def asset_url(tag: str) -> str:
    return (f'https://github.com/{REPOSITORY}/releases/download/'
            f'{tag}/{ASSET_NAME}')


def asset_urls(tag: str) -> list:
    """Newest name first, then the names older builds ask for."""
    return [f'https://github.com/{REPOSITORY}/releases/download/{tag}/{name}'
            for name in (ASSET_NAME,) + LEGACY_ASSET_NAMES]


def check(current: str, timeout: float = 8.0) -> dict | None:
    """Return release details when a newer version exists and is not snoozed."""
    tag = None
    release = None
    try:
        tag = latest_tag_by_redirect(timeout)
    except Exception:
        tag = None
    if not tag:
        try:
            release = latest_release(timeout)
        except Exception:
            return None
        if not release:
            return None
        tag = release.get('tag_name') or ''

    remote = parse_version(tag)
    local = parse_version(current)
    if not remote or not local or remote <= local:
        return None

    settings = load_settings()
    until = float(settings.get('snooze_until') or 0)
    if until > time.time():
        return None

    notes = ''
    published = ''
    if release is None:
        try:
            release = latest_release(timeout)
        except Exception:
            release = None
    if release:
        notes = (release.get('body') or '')[:NOTES_LIMIT]
        published = release.get('published_at') or ''
    if not notes:
        notes = release_notes(tag)[:NOTES_LIMIT]

    return {
        'tag': tag,
        'url': f'https://github.com/{REPOSITORY}/releases/tag/{tag}',
        'notes': notes,
        'asset': (find_asset(release) if release else None) or asset_url(tag),
        'asset_fallbacks': asset_urls(tag),
        'published': published,
    }


def snooze(days: int) -> None:
    settings = load_settings()
    settings['snooze_until'] = time.time() + days * 86400
    save_settings(settings)


def download(url: str, dest: Path, progress=None, timeout: float = 60.0) -> Path:
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=timeout,
                                context=_ssl_context()) as response:
        total = int(response.headers.get('Content-Length') or 0)
        done = 0
        with open(dest, 'wb') as handle:
            while True:
                chunk = response.read(262144)
                if not chunk:
                    break
                handle.write(chunk)
                done += len(chunk)
                if progress is not None:
                    progress(done, total)
    if total and done != total:
        dest.unlink(missing_ok=True)
        raise RuntimeError(f'incomplete download: got {done} of {total} bytes')
    if done < 1024 * 1024:
        dest.unlink(missing_ok=True)
        raise RuntimeError(f'download too small: {done} bytes')
    return dest


def _no_window_flags() -> int:
    """CREATE_NO_WINDOW, never DETACHED_PROCESS.

    A detached process has no console, so cmd assigns a fresh console to every
    console child it starts - tasklist and find each get one, which is the black
    window users see. Those children then inherit that console instead of the pipe
    cmd meant to give them, and on some Windows builds find blocks forever with no
    EOF, so the batch never reaches the install step. CREATE_NO_WINDOW hides the
    console without detaching, and no extra console is created.
    """
    return getattr(subprocess, 'CREATE_NO_WINDOW', 0x08000000)


def build_install_script(setup_path: Path, app_dir: Path, exe_name: str) -> Path:
    """Wait for this process to exit, install silently, then relaunch."""
    script = Path(tempfile.gettempdir()) / f'cl_update_{int(time.time())}.bat'
    lines = [
        '@echo off',
        'setlocal',
        f'set "SETUP={setup_path}"',
        f'set "APPDIR={app_dir}"',
        f'set "EXE={exe_name}"',
        f'set "LOG=%TEMP%\\cl_update_{int(time.time())}.log"',
        'call :note start',
        f'ping -n 3 127.0.0.1 >nul',
        'taskkill /F /IM "%EXE%" >nul 2>&1',
        'call :note killed rc=%errorlevel%',
        'ping -n 2 127.0.0.1 >nul',
        '"%SETUP%" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART',
        'call :note setup rc=%errorlevel%',
        'ping -n 4 127.0.0.1 >nul',
        'if exist "%APPDIR%\\%EXE%" start "" "%APPDIR%\\%EXE%"',
        'if not exist "%APPDIR%\\%EXE%" for %%f in ("%APPDIR%\\*-Analyser.exe") do if exist "%%f" start "" "%%f"',
        'call :note done',
        'del "%~f0" 2>nul',
        'exit /b 0',
        ':note',
        'echo [%DATE% %TIME%] %* >> "%LOG%"',
        'exit /b 0',
    ]
    script.write_text('\r\n'.join(lines), encoding='ascii', newline='')
    return script


def _looks_like_installer(path: Path) -> bool:
    try:
        with open(path, 'rb') as handle:
            head = handle.read(2)
        return head == b'MZ'
    except Exception:
        return False


def apply_update(setup_path: Path, app_dir: Path | None = None,
                 exe_name: str | None = None) -> None:
    if not _looks_like_installer(Path(setup_path)):
        raise RuntimeError(
            'the downloaded file is not a Windows installer; refusing to run it')
    exe = Path(sys.executable)
    target_dir = Path(app_dir) if app_dir else exe.parent
    target_exe = exe_name or exe.name
    script = build_install_script(setup_path, target_dir, target_exe)
    subprocess.Popen(['cmd', '/c', str(script)],
                     creationflags=_no_window_flags())

def is_frozen() -> bool:
    return bool(getattr(sys, 'frozen', False))