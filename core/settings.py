from __future__ import annotations

import json
import os
import shutil
import threading
from pathlib import Path

_LOCK = threading.RLock()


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


def read_all() -> dict:
    with _LOCK:
        try:
            data = json.loads(settings_path().read_text(encoding='utf-8'))
        except Exception:
            return {}
    return data if isinstance(data, dict) else {}


def write_section(section: str, values) -> None:
    """Read, replace one key, write atomically - so a concurrent writer cannot
    drop the other sections."""
    with _LOCK:
        data = read_all()
        data[section] = values
        path = settings_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_name(path.name + '.tmp')
            temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
            temp.replace(path)
        except Exception:
            pass
