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

SPECTRUM_DEFAULTS = {
    'font_family': '',
    'font_size': 10,
    'bold': False,
    'dpi': 300,
    'background': 'dark',
    'transparent': False,
    'grid': True,
    'band': True,
    'label_plate': True,
    'legend_frame': True,
    'legend_position': 'ur',
    'legend_offset': [0.0, 0.0],
}

LEGEND_POSITIONS = (
    ('ul', 'Upper left'),
    ('ur', 'Upper right'),
    ('ll', 'Lower left'),
    ('lr', 'Lower right'),
)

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
    'legend_frame': True,
    'scale_bar': dict(SCALE_BAR_DEFAULTS),
    'ruler': dict(RULER_DEFAULTS),
    'spectrum': dict(SPECTRUM_DEFAULTS),
}

BACKGROUNDS = (
    ('dark', 'Dark'),
    ('light', 'Light'),
    ('white', 'White'),
)


def defaults() -> dict:
    preset = dict(DEFAULTS)
    preset['scale_bar'] = dict(SCALE_BAR_DEFAULTS)
    preset['ruler'] = dict(RULER_DEFAULTS)
    preset['spectrum'] = dict(SPECTRUM_DEFAULTS,
                              legend_offset=list(SPECTRUM_DEFAULTS['legend_offset']))
    return preset


def _merge_spectrum(raw) -> dict:
    merged = dict(SPECTRUM_DEFAULTS)
    if isinstance(raw, dict):
        merged.update({k: v for k, v in raw.items() if k in SPECTRUM_DEFAULTS})
    if merged['background'] not in [key for key, _ in BACKGROUNDS]:
        merged['background'] = SPECTRUM_DEFAULTS['background']
    try:
        merged['font_size'] = max(4, min(48, int(merged['font_size'])))
    except (TypeError, ValueError):
        merged['font_size'] = SPECTRUM_DEFAULTS['font_size']
    try:
        merged['dpi'] = max(72, min(1200, int(merged['dpi'])))
    except (TypeError, ValueError):
        merged['dpi'] = SPECTRUM_DEFAULTS['dpi']
    for key in ('bold', 'transparent', 'grid', 'band', 'label_plate', 'legend_frame'):
        merged[key] = bool(merged.get(key))
    merged['font_family'] = str(merged.get('font_family') or '')
    if merged.get('legend_position') not in [key for key, _ in LEGEND_POSITIONS]:
        merged['legend_position'] = SPECTRUM_DEFAULTS['legend_position']
    offset = merged.get('legend_offset')
    if isinstance(offset, (list, tuple)) and len(offset) == 2:
        try:
            merged['legend_offset'] = [max(-0.45, min(0.45, float(offset[0]))),
                                       max(-0.45, min(0.45, float(offset[1])))]
        except (TypeError, ValueError):
            merged['legend_offset'] = [0.0, 0.0]
    else:
        merged['legend_offset'] = [0.0, 0.0]
    return merged


def legend_anchor(style: dict) -> tuple:
    """Legend location and anchor for the requested corner plus its nudge."""
    key = (style or {}).get('legend_position', 'ur')
    if key not in [item for item, _ in LEGEND_POSITIONS]:
        key = 'ur'
    loc = {'ul': 'upper left', 'ur': 'upper right',
           'll': 'lower left', 'lr': 'lower right'}[key]
    offset = (style or {}).get('legend_offset') or [0.0, 0.0]
    try:
        dx, dy = float(offset[0]), float(offset[1])
    except (TypeError, ValueError, IndexError):
        dx, dy = 0.0, 0.0
    x = (0.0 if key in ('ul', 'll') else 1.0) + dx
    y = (1.0 if key in ('ul', 'ur') else 0.0) + dy
    return loc, (x, y)


def spectrum_style(preset: dict | None = None) -> dict:
    """The resolved style used by spectrum figures (ROI average, fitted spectra)."""
    preset = load() if preset is None else preset
    return _merge_spectrum(preset.get('spectrum'))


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
        return defaults()
    preset = data.get('export_preset')
    if not isinstance(preset, dict):
        return defaults()
    return _merge_preset(preset)


def _merge_preset(raw: dict) -> dict:
    merged = defaults()
    merged.update({k: v for k, v in raw.items()
                   if k in DEFAULTS and k not in ('scale_bar', 'ruler', 'spectrum')})
    merged['scale_bar'] = _merge_scale_bar(raw.get('scale_bar'))
    merged['ruler'] = _merge_ruler(raw.get('ruler'))
    merged['spectrum'] = _merge_spectrum(raw.get('spectrum'))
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
    merged['legend_frame'] = bool(merged.get('legend_frame', True))
    merged['font_family'] = str(merged.get('font_family') or '')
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
    payload.update({k: preset.get(k, DEFAULTS[k]) for k in DEFAULTS if k != 'spectrum'})
    payload['spectrum'] = _merge_spectrum(preset.get('spectrum'))
    Path(path).write_text(json.dumps(payload, indent=2), encoding='utf-8')


def from_file(path) -> dict:
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, dict):
        raise ValueError('the file does not contain a preset object')
    kind = raw.get('kind')
    if kind and kind != 'cl-tiff-analyser/image-preset':
        raise ValueError(f'unexpected preset kind: {kind}')
    return _merge_preset(raw)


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
        style_map_legend(axes.get_legend(), preset, foreground, face)
    return face


def _snapshot_text(text) -> tuple:
    patch = text.get_bbox_patch()
    bbox = None
    if patch is not None:
        bbox = (patch.get_facecolor(), patch.get_edgecolor(), patch.get_alpha(),
                patch.get_boxstyle(), patch.get_linewidth())
    return (text.get_color(), text.get_fontsize(), text.get_fontweight(),
            text.get_fontfamily(), bbox)


def _restore_text(text, saved: tuple) -> None:
    color, size, weight, family, bbox = saved
    text.set_color(color)
    text.set_fontsize(size)
    text.set_fontweight(weight)
    text.set_fontfamily(family)
    if bbox is None:
        if text.get_bbox_patch() is not None:
            text.set_bbox(None)
    else:
        face, edge, alpha, style, width = bbox
        text.set_bbox(dict(boxstyle=style, facecolor=face, edgecolor=edge,
                           alpha=alpha, linewidth=width))


def _snapshot_legend(legend):
    if legend is None:
        return None
    frame = legend.get_frame()
    return {
        'texts': [(text.get_color(), text.get_fontsize(), text.get_fontweight(),
                   text.get_fontfamily()) for text in legend.get_texts()],
        'face': frame.get_facecolor() if frame is not None else None,
        'edge': frame.get_edgecolor() if frame is not None else None,
        'frame_on': legend.get_frame_on(),
    }


def _restore_legend(legend, saved) -> None:
    if legend is None or not saved:
        return
    for text, values in zip(legend.get_texts(), saved['texts']):
        text.set_color(values[0])
        text.set_fontsize(values[1])
        text.set_fontweight(values[2])
        text.set_fontfamily(values[3])
    if saved.get('frame_on') is not None:
        legend.set_frame_on(saved['frame_on'])
    frame = legend.get_frame()
    if frame is not None:
        if saved.get('face') is not None:
            frame.set_facecolor(saved['face'])
        if saved.get('edge') is not None:
            frame.set_edgecolor(saved['edge'])


def snapshot_figure(figure) -> dict:
    """Remember the look of a figure so restore_figure can put it back."""
    return _snapshot_figure(figure)


def restore_figure(figure, snapshot: dict) -> None:
    _restore_figure(figure, snapshot)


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
            'texts': [_snapshot_text(text) for text in axes.texts],
            'legend': _snapshot_legend(axes.get_legend()),
            'collections': [item.get_visible() for item in axes.collections],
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
        for text, saved in zip(axes.texts, entry.get('texts', [])):
            _restore_text(text, saved)
        _restore_legend(axes.get_legend(), entry.get('legend'))
        for item, visible in zip(axes.collections, entry.get('collections', [])):
            item.set_visible(visible)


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


def _spectrum_legend_size(style: dict) -> int:
    return max(4, int(style.get('font_size', 10)) - 2)


def _spectrum_label_size(style: dict) -> int:
    return max(4, int(style.get('font_size', 10)) - 3)


def _spectrum_plate(style: dict) -> str:
    if style.get('transparent') or style.get('background') != 'dark':
        return '#ffffff'
    return '#0b1016'


def style_map_legend(legend, preset: dict, foreground: str, face: str) -> None:
    """Restyle a map-figure legend from the map preset (font, size, weight, frame)."""
    if legend is None:
        return
    family = preset.get('font_family') or None
    weight = 'bold' if preset.get('bold') else 'normal'
    try:
        size = max(4, int(preset.get('font_size', 10)) - 2)
    except (TypeError, ValueError):
        size = 8
    for text in legend.get_texts():
        text.set_color(foreground)
        text.set_fontsize(size)
        text.set_fontweight(weight)
        if family:
            text.set_fontfamily(family)
    framed = bool(preset.get('legend_frame', True))
    legend.set_frame_on(framed)
    if framed:
        frame = legend.get_frame()
        if frame is not None:
            frame.set_edgecolor(foreground)
            frame.set_facecolor('none' if face == 'none' else face)

def style_legend(legend, style: dict, foreground: str, face: str) -> None:
    """Restyle a legend's text and frame; legend_frame=False drops border and background."""
    if legend is None:
        return
    family = style.get('font_family') or None
    weight = 'bold' if style.get('bold') else 'normal'
    size = _spectrum_legend_size(style)
    for text in legend.get_texts():
        text.set_color(foreground)
        text.set_fontsize(size)
        text.set_fontweight(weight)
        if family:
            text.set_fontfamily(family)
    framed = bool(style.get('legend_frame', True))
    legend.set_frame_on(framed)
    if framed:
        frame = legend.get_frame()
        if frame is not None:
            frame.set_edgecolor(foreground)
            frame.set_facecolor('none' if face == 'none' else face)


def apply_spectrum_style(figure, preset: dict | None = None, labels: bool = True) -> str:
    """Restyle a spectrum figure: text, legend, peak labels, band and plate."""
    preset = load() if preset is None else preset
    style = spectrum_style(preset)
    face = apply_to_figure(figure, style)
    foreground = resolve_foreground(style)
    family = style.get('font_family') or None
    weight = 'bold' if style.get('bold') else 'normal'
    label_size = _spectrum_label_size(style)
    plate = _spectrum_plate(style)
    for axes in figure.axes:
        style_legend(axes.get_legend(), style, foreground, face)
        if not labels:
            continue
        for text in axes.texts:
            text.set_fontsize(label_size)
            text.set_fontweight(weight)
            if family:
                text.set_fontfamily(family)
            patch = text.get_bbox_patch()
            if not style.get('label_plate'):
                text.set_bbox(None)
            elif patch is not None:
                patch.set_facecolor(plate)
        for item in axes.collections:
            if item.get_label() == 'min-max band':
                item.set_visible(bool(style.get('band')))
    return face


def save_spectrum_figure(figure, path, preset: dict | None = None) -> None:
    """Write a spectrum figure with the spectrum preset, then restore it."""
    preset = load() if preset is None else preset
    style = spectrum_style(preset)
    snapshot = _snapshot_figure(figure)
    try:
        face = apply_spectrum_style(figure, preset)
        figure.savefig(path, dpi=style.get('dpi', 300), facecolor=face,
                       bbox_inches='tight', transparent=(face == 'none'))
    finally:
        _restore_figure(figure, snapshot)
        canvas = getattr(figure, 'canvas', None)
        if canvas is not None:
            try:
                canvas.draw_idle()
            except Exception:
                pass
