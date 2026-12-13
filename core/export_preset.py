from __future__ import annotations

import json
from pathlib import Path

DEFAULTS = {
    'background': 'dark',
    'font_family': '',
    'font_size': 10,
    'bold': False,
    'dpi': 300,
    'grid': True,
    'transparent': False,
}

BACKGROUNDS = (
    ('dark', 'Dark'),
    ('light', 'Light'),
    ('white', 'White'),
)


def settings_path() -> Path:
    import os
    base = os.environ.get('APPDATA') or str(Path.home())
    return Path(base) / 'ODEMIS-Analyser' / 'settings.json'


def load() -> dict:
    try:
        data = json.loads(settings_path().read_text(encoding='utf-8'))
    except Exception:
        return dict(DEFAULTS)
    preset = data.get('export_preset')
    if not isinstance(preset, dict):
        return dict(DEFAULTS)
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in preset.items() if k in DEFAULTS})
    return merged


def save(preset: dict) -> None:
    path = settings_path()
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        data = {}
    data['export_preset'] = {k: preset.get(k, DEFAULTS[k]) for k in DEFAULTS}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding='utf-8')
    except Exception:
        pass


def available_fonts() -> list:
    from PyQt6.QtGui import QFontDatabase
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return []
    families = QFontDatabase.families()
    return [f for f in families if not f.startswith('@')]


def to_file(preset: dict, path) -> None:
    payload = {'kind': 'odemis-tiff-analyser/image-preset', 'version': 1}
    payload.update({k: preset.get(k, DEFAULTS[k]) for k in DEFAULTS})
    Path(path).write_text(json.dumps(payload, indent=2), encoding='utf-8')


def from_file(path) -> dict:
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, dict):
        raise ValueError('the file does not contain a preset object')
    kind = raw.get('kind')
    if kind and kind != 'odemis-tiff-analyser/image-preset':
        raise ValueError(f'unexpected preset kind: {kind}')
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in raw.items() if k in DEFAULTS})
    merged['background'] = merged['background'] if merged['background'] in \
        [key for key, _ in BACKGROUNDS] else DEFAULTS['background']
    try:
        merged['font_size'] = max(4, min(48, int(merged['font_size'])))
        merged['dpi'] = max(72, min(1200, int(merged['dpi'])))
    except (TypeError, ValueError):
        merged['font_size'] = DEFAULTS['font_size']
        merged['dpi'] = DEFAULTS['dpi']
    merged['bold'] = bool(merged['bold'])
    merged['grid'] = bool(merged['grid'])
    merged['transparent'] = bool(merged['transparent'])
    merged['font_family'] = str(merged.get('font_family') or '')
    return merged


def resolve_background(preset: dict) -> str:
    if preset.get('transparent'):
        return 'none'
    return {'dark': '#121922', 'light': '#f2f5f9', 'white': '#ffffff'}.get(
        preset.get('background', 'dark'), '#121922')


def resolve_foreground(preset: dict) -> str:
    return '#ffffff' if preset.get('background') == 'dark' else '#1f2a37'


def apply_to_figure(figure, preset: dict | None = None) -> str:
    """Restyle an existing figure so it matches the preset; returns the face colour."""
    preset = preset or load()
    background = resolve_background(preset)
    foreground = resolve_foreground(preset)
    face = 'none' if background == 'none' else background
    family = preset.get('font_family') or None
    weight = 'bold' if preset.get('bold') else 'normal'
    size = preset.get('font_size', 10)
    tick_size = max(4, size - 1)
    figure.set_facecolor(face)
    for axes in figure.axes:
        axes.set_facecolor(face)
        title = axes.get_title()
        if title:
            axes.title.set_color(foreground)
            axes.title.set_fontsize(size + 1)
            axes.title.set_fontweight(weight)
            if family:
                axes.title.set_fontfamily(family)
        for axis in (axes.xaxis, axes.yaxis):
            label = axis.label
            if label.get_text():
                label.set_color(foreground)
                label.set_fontsize(size)
                label.set_fontweight(weight)
                if family:
                    label.set_fontfamily(family)
            for tick in axis.get_ticklabels():
                tick.set_color(foreground)
                tick.set_fontsize(tick_size)
                tick.set_fontweight(weight)
                if family:
                    tick.set_fontfamily(family)
        for spine in axes.spines.values():
            spine.set_color(foreground)
        if preset.get('grid'):
            axes.grid(True, color=foreground, alpha=0.25, linewidth=0.5)
        else:
            axes.grid(False)
        axes.set_axisbelow(True)
    return face


def save_figure(figure, path, preset: dict | None = None) -> None:
    """Apply the preset and write the figure at its resolution."""
    preset = preset or load()
    face = apply_to_figure(figure, preset)
    figure.savefig(path, dpi=preset.get('dpi', 300), facecolor=face,
                   bbox_inches='tight', transparent=(face == 'none'))
