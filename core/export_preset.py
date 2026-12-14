from __future__ import annotations

import json
from pathlib import Path

SCALE_BAR_DEFAULTS = {
    'enabled': False,
    'length_nm': 500,
    'position': 'br',
    'color': '',
    'line_width': 2.0,
    'font_size': 10,
    'backdrop': True,
    'offset': [0.0, 0.0],
}

RULER_DEFAULTS = {
    'enabled': True,
    'color': '',
    'font_size': 9,
    'line_width': 1.8,
    'backdrop': True,
}

SCALE_POSITIONS = (
    ('tl', 'Top left'),
    ('tr', 'Top right'),
    ('bl', 'Bottom left'),
    ('br', 'Bottom right'),
)

DEFAULTS = {
    'background': 'dark',
    'font_family': '',
    'font_size': 10,
    'bold': False,
    'dpi': 300,
    'grid': True,
    'transparent': False,
    'scale_bar': dict(SCALE_BAR_DEFAULTS),
    'ruler': dict(RULER_DEFAULTS),
}

BACKGROUNDS = (
    ('dark', 'Dark'),
    ('light', 'Light'),
    ('white', 'White'),
)


def settings_path() -> Path:
    import os
    base = os.environ.get('APPDATA') or str(Path.home())
    return Path(base) / 'CL-Analyser' / 'settings.json'


def _merge_ruler(raw) -> dict:
    merged = dict(RULER_DEFAULTS)
    if isinstance(raw, dict):
        merged.update({k: v for k, v in raw.items() if k in RULER_DEFAULTS})
    merged['enabled'] = bool(merged['enabled'])
    merged['backdrop'] = bool(merged.get('backdrop', True))
    merged['color'] = str(merged.get('color') or '')
    try:
        merged['font_size'] = max(4, min(48, int(merged['font_size'])))
    except (TypeError, ValueError):
        merged['font_size'] = RULER_DEFAULTS['font_size']
    try:
        merged['line_width'] = max(0.5, min(12.0, float(merged['line_width'])))
    except (TypeError, ValueError):
        merged['line_width'] = RULER_DEFAULTS['line_width']
    return merged


def ruler_color(preset: dict) -> str:
    color = (preset.get('ruler') or {}).get('color') or ''
    return color.strip() or resolve_foreground(preset)


def _merge_scale_bar(raw) -> dict:
    merged = dict(SCALE_BAR_DEFAULTS)
    if isinstance(raw, dict):
        merged.update({k: v for k, v in raw.items() if k in SCALE_BAR_DEFAULTS})
    positions = [key for key, _ in SCALE_POSITIONS]
    if merged['position'] not in positions:
        merged['position'] = SCALE_BAR_DEFAULTS['position']
    try:
        merged['length_nm'] = max(1.0, float(merged['length_nm']))
    except (TypeError, ValueError):
        merged['length_nm'] = SCALE_BAR_DEFAULTS['length_nm']
    try:
        merged['line_width'] = max(0.5, min(20.0, float(merged['line_width'])))
    except (TypeError, ValueError):
        merged['line_width'] = SCALE_BAR_DEFAULTS['line_width']
    try:
        merged['font_size'] = max(4, min(48, int(merged['font_size'])))
    except (TypeError, ValueError):
        merged['font_size'] = SCALE_BAR_DEFAULTS['font_size']
    merged['enabled'] = bool(merged['enabled'])
    merged['backdrop'] = bool(merged.get('backdrop', True))
    merged['color'] = str(merged.get('color') or SCALE_BAR_DEFAULTS['color'])
    offset = merged.get('offset')
    if isinstance(offset, (list, tuple)) and len(offset) == 2:
        try:
            merged['offset'] = [max(-0.45, min(0.45, float(offset[0]))),
                                max(-0.45, min(0.45, float(offset[1])))]
        except (TypeError, ValueError):
            merged['offset'] = [0.0, 0.0]
    else:
        merged['offset'] = [0.0, 0.0]
    return merged


def scale_bar_color(preset: dict) -> str:
    bar = preset.get('scale_bar') or {}
    color = (bar.get('color') or '').strip()
    if color:
        return color
    return resolve_foreground(preset)


def load() -> dict:
    try:
        data = json.loads(settings_path().read_text(encoding='utf-8'))
    except Exception:
        return dict(DEFAULTS)
    preset = data.get('export_preset')
    if not isinstance(preset, dict):
        return dict(DEFAULTS)
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in preset.items()
                   if k in DEFAULTS and k != 'scale_bar'})
    merged['scale_bar'] = _merge_scale_bar(preset.get('scale_bar'))
    merged['ruler'] = _merge_ruler(preset.get('ruler'))
    return merged


def save(preset: dict) -> None:
    from core import settings
    settings.write_section(
        'export_preset', {k: preset.get(k, DEFAULTS[k]) for k in DEFAULTS})


def available_fonts() -> list:
    from PyQt6.QtGui import QFontDatabase
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return []
    families = QFontDatabase.families()
    return [f for f in families if not f.startswith('@')]


def to_file(preset: dict, path) -> None:
    payload = {'kind': 'cl-tiff-analyser/image-preset', 'version': 1}
    payload.update({k: preset.get(k, DEFAULTS[k]) for k in DEFAULTS})
    Path(path).write_text(json.dumps(payload, indent=2), encoding='utf-8')


def from_file(path) -> dict:
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, dict):
        raise ValueError('the file does not contain a preset object')
    kind = raw.get('kind')
    if kind and kind != 'cl-tiff-analyser/image-preset':
        raise ValueError(f'unexpected preset kind: {kind}')
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in raw.items()
                   if k in DEFAULTS and k != 'scale_bar'})
    merged['scale_bar'] = _merge_scale_bar(raw.get('scale_bar'))
    merged['ruler'] = _merge_ruler(raw.get('ruler'))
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


def draw_scale_bar(axes, preset: dict, width_um: float) -> None:
    """Draw a labelled bar of the requested length, sized by the image width."""
    bar = preset.get('scale_bar') or {}
    if not bar.get('enabled'):
        return
    if not (width_um and width_um > 0):
        return
    length_nm = float(bar.get('length_nm', 500))
    length_um = length_nm / 1000.0
    fraction = length_um / width_um
    if fraction <= 0 or fraction >= 0.85:
        return
    color = bar.get('color', '#ffffff')
    weight = 2.5 if preset.get('bold') else 1.5
    position = bar.get('position', 'br')
    margin = 0.06
    offset = bar.get('offset') or [0.0, 0.0]
    shift_x = float(offset[0]) if len(offset) > 0 else 0.0
    shift_y = float(offset[1]) if len(offset) > 1 else 0.0
    y_fraction = (1.0 - margin if position in ('tl', 'tr') else margin) + shift_y
    x_start = ((1.0 - margin - fraction)
               if position in ('tr', 'br') else margin) + shift_x
    y_fraction = max(0.02, min(0.96, y_fraction))
    x_start = max(0.01, min(0.99 - fraction, x_start))
    x_end = x_start + fraction
    axes.plot([x_start, x_end], [y_fraction, y_fraction],
              transform=axes.transAxes, color=color,
              linewidth=float(bar.get('line_width', 2.0)),
              solid_capstyle='butt', clip_on=False, zorder=20)
    label = f'{length_nm:g} nm'
    above = position in ('bl', 'br')
    gap = 4 + float(bar.get('line_width', 2.0))
    axes.annotate(
        label,
        xy=((x_start + x_end) / 2, y_fraction),
        xycoords='axes fraction',
        xytext=(0, gap if above else -gap),
        textcoords='offset points',
        color=color,
        fontsize=int(bar.get('font_size', 10)),
        fontweight='bold' if preset.get('bold') else 'normal',
        fontfamily=(preset.get('font_family') or None),
        ha='center',
        va='bottom' if above else 'top',
        clip_on=False,
        zorder=20,
        annotation_clip=False,
        bbox=(dict(boxstyle='round,pad=0.25', edgecolor='none',
                   facecolor=('#ffffff'
                              if str(color).lower() != '#ffffff'
                              else '#0f141b'),
                   alpha=0.75)
              if bar.get('backdrop', True) else None))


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
            offset = axis.get_offset_text()
            if offset is not None:
                offset.set_color(foreground)
                offset.set_fontsize(tick_size)
                if family:
                    offset.set_fontfamily(family)
        for spine in axes.spines.values():
            spine.set_color(foreground)
        if preset.get('grid'):
            axes.grid(True, color=foreground, alpha=0.25, linewidth=0.5)
        else:
            axes.grid(False)
        axes.set_axisbelow(True)
    return face


def _snapshot_figure(figure) -> dict:
    snapshot = {'face': figure.get_facecolor(), 'dpi': figure.get_dpi(), 'axes': []}
    for axes in figure.axes:
        entry = {
            'face': axes.get_facecolor(),
            'title': (axes.title.get_color(), axes.title.get_fontsize(),
                      axes.title.get_fontweight(), axes.title.get_fontfamily()),
            'spines': {key: spine.get_edgecolor()
                       for key, spine in axes.spines.items()},
            'xgrid': any(line.get_visible() for line in axes.get_xgridlines()),
            'ygrid': any(line.get_visible() for line in axes.get_ygridlines()),
            'axis': [],
        }
        for axis in (axes.xaxis, axes.yaxis):
            offset = axis.get_offset_text()
            entry['axis'].append({
                'label': (axis.label.get_color(), axis.label.get_fontsize(),
                          axis.label.get_fontweight(),
                          axis.label.get_fontfamily()),
                'ticks': [(tick.get_color(), tick.get_fontsize(),
                           tick.get_fontweight(), tick.get_fontfamily())
                          for tick in axis.get_ticklabels()],
                'offset': (offset.get_color(), offset.get_fontsize(),
                           offset.get_fontweight()),
            })
        snapshot['axes'].append(entry)
    return snapshot


def _restore_figure(figure, snapshot: dict) -> None:
    figure.set_facecolor(snapshot['face'])
    figure.set_dpi(snapshot.get('dpi', figure.get_dpi()))
    for axes, entry in zip(figure.axes, snapshot['axes']):
        axes.set_facecolor(entry['face'])
        color, size, weight, family = entry['title']
        axes.title.set_color(color)
        axes.title.set_fontsize(size)
        axes.title.set_fontweight(weight)
        axes.title.set_fontfamily(family)
        for axis, values in zip((axes.xaxis, axes.yaxis), entry['axis']):
            color, size, weight, family = values['label']
            axis.label.set_color(color)
            axis.label.set_fontsize(size)
            axis.label.set_fontweight(weight)
            axis.label.set_fontfamily(family)
            for tick, tick_values in zip(axis.get_ticklabels(), values['ticks']):
                tick.set_color(tick_values[0])
                tick.set_fontsize(tick_values[1])
                tick.set_fontweight(tick_values[2])
                tick.set_fontfamily(tick_values[3])
            offset = axis.get_offset_text()
            offset.set_color(values['offset'][0])
            offset.set_fontsize(values['offset'][1])
            offset.set_fontweight(values['offset'][2])
        for key, edge in entry['spines'].items():
            if key in axes.spines:
                axes.spines[key].set_edgecolor(edge)
        axes.xaxis.grid(entry['xgrid'])
        axes.yaxis.grid(entry['ygrid'])


def save_figure(figure, path, preset: dict | None = None) -> None:
    """Restyle, write, then put the figure back the way it was."""
    preset = preset or load()
    snapshot = _snapshot_figure(figure)
    try:
        face = apply_to_figure(figure, preset)
        figure.savefig(path, dpi=preset.get('dpi', 300), facecolor=face,
                       bbox_inches='tight', transparent=(face == 'none'))
    finally:
        _restore_figure(figure, snapshot)
        canvas = getattr(figure, 'canvas', None)
        if canvas is not None:
            try:
                canvas.draw_idle()
            except Exception:
                pass
