from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPOSITORY = 'xmuiewst/odemis-tiff-analyser-install'
RELEASES_API = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
RELEASES_PAGE = f'https://github.com/{REPOSITORY}/releases/latest'
ASSET_NAME = 'ODEMIS-Analyser-portable.zip'
USER_AGENT = 'ODEMIS-Analyser'

SNOOZE_OPTIONS = (('day', 1, 'one day'), ('week', 7, 'one week'), ('month', 30, 'one month'))


def settings_path() -> Path:
    base = os.environ.get('APPDATA') or str(Path.home())
    return Path(base) / 'ODEMIS-Analyser' / 'settings.json'


def load_settings() -> dict:
    path = settings_path()
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    path = settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding='utf-8')
    except Exception:
        pass


def parse_version(text: str) -> tuple:
    numbers = re.findall(r'\d+', text or '')
    return tuple(int(n) for n in numbers[:3]) if numbers else ()


def latest_release(timeout: float = 8.0) -> dict | None:
    request = urllib.request.Request(
        RELEASES_API,
        headers={'User-Agent': USER_AGENT, 'Accept': 'application/vnd.github+json'},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def find_asset(release: dict) -> str | None:
    for asset in release.get('assets') or []:
        if asset.get('name') == ASSET_NAME:
            return asset.get('browser_download_url')
    return None


def check(current: str, timeout: float = 8.0) -> dict | None:
    """Return release details when a newer version exists and is not snoozed."""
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

    return {
        'tag': tag,
        'url': release.get('html_url') or RELEASES_PAGE,
        'notes': (release.get('body') or '')[:1500],
        'asset': find_asset(release),
        'published': release.get('published_at') or '',
    }


def snooze(days: int) -> None:
    settings = load_settings()
    settings['snooze_until'] = time.time() + days * 86400
    save_settings(settings)


def download(url: str, dest: Path, progress=None, timeout: float = 60.0) -> Path:
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=timeout) as response:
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
    return dest


def build_replace_script(app_dir: Path, source_dir: Path, exe_name: str) -> Path:
    """A batch file that waits for this process to exit, swaps the tree, relaunches."""
    script = Path(tempfile.gettempdir()) / f'odemis_update_{int(time.time())}.bat'
    lines = [
        '@echo off',
        'setlocal',
        f'set "TARGET={app_dir}"',
        f'set "SOURCE={source_dir}"',
        f'set "EXE={exe_name}"',
        'timeout /t 2 /nobreak >nul',
        ':wait',
        'tasklist /FI "IMAGENAME eq %EXE%" 2>nul | find /I "%EXE%" >nul',
        'if not errorlevel 1 (',
        '    timeout /t 1 /nobreak >nul',
        '    goto wait',
        ')',
        'robocopy "%SOURCE%" "%TARGET%" /E /IS /NFL /NDL /NJH /NJS /R:2 /W:1 >nul',
        'start "" "%TARGET%""\\""%EXE%"',
        'rmdir /s /q "%SOURCE%" 2>nul',
        'del "%~f0" 2>nul',
    ]
    script.write_text('\r\n'.join(lines), encoding='ascii')
    return script


def apply_update(zip_path: Path, app_dir: Path, exe_name: str) -> None:
    stage = Path(tempfile.mkdtemp(prefix='odemis_stage_'))
    shutil.unpack_archive(str(zip_path), str(stage))
    inner = stage / 'ODEMIS-Analyser'
    source = inner if inner.is_dir() else stage
    script = build_replace_script(app_dir, source, exe_name)
    subprocess.Popen(['cmd', '/c', str(script)],
                     creationflags=getattr(subprocess, 'DETACHED_PROCESS', 0))


def is_frozen() -> bool:
    return bool(getattr(sys, 'frozen', False))