#!/usr/bin/env python3
"""Headless MCP server for CL TIFF Analyser - stdio JSON-RPC, no Qt."""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import export_preset
from core.fitting import fit_multi_peak
from core.geometry import clamp_bounds, crop_cube
from core.mappings import FWHM_METHODS, MAPPING_MODES, compute_mapping
from core.processing import (DENOISE_OPTIONS, apply_denoise, denoise_statistics,
                             hann_smooth)
from core.reader import read_odemis_tiff
from core.trends import fit_by_kind
from core.writer import write_cropped_tiff

SERVER_NAME = 'cl-tiff-analyser'
PROTOCOL_VERSION = '2025-03-26'


def _app_version() -> str:
    try:
        text = (ROOT / 'app.py').read_text(encoding='utf-8')
        match = re.search(r"APP_VERSION\s*=\s*'([^']+)", text)
        if match:
            return match.group(1)
    except Exception:
        pass
    return '0'


SERVER_VERSION = _app_version()
MODES = [key for key, _ in MAPPING_MODES] + [key for key, _ in FWHM_METHODS
                                             if key not in dict(MAPPING_MODES)]
DENOISE_MODES = [key for key, _ in DENOISE_OPTIONS]

_CACHE: dict = {}
_ORDER: list = []
_DENOISED: dict = {}


def _load(path: str):
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise ValueError(f'File not found: {path}')
    key = str(p)
    try:
        stamp = p.stat().st_mtime
    except OSError:
        stamp = 0.0
    hit = _CACHE.get(key)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    data = read_odemis_tiff(p)
    _CACHE[key] = (stamp, data)
    _DENOISED.clear()
    _ORDER.append(key)
    while len(_ORDER) > 2:
        old = _ORDER.pop(0)
        if old != key:
            _CACHE.pop(old, None)
    return data


def _cube_for(data, denoise: str):
    if not denoise or denoise == 'off':
        return data.spectral_cube
    if denoise not in DENOISE_MODES:
        raise ValueError(f'Unknown denoise mode {denoise!r}; expected one of: '
                         + ', '.join(DENOISE_MODES))
    key = (str(data.fullpath), denoise)
    cached = _DENOISED.get(key)
    if cached is not None:
        return cached
    cube, _label, _explained = apply_denoise(data.spectral_cube, denoise)
    _DENOISED.clear()
    _DENOISED[key] = cube
    return cube


def _plain(value):
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return _plain(value.tolist())
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    if value is None or isinstance(value, str):
        return value
    return str(value)


def _roi_cube(cube, roi):
    if roi is None:
        return cube, None
    if len(roi) != 4:
        raise ValueError('roi must be [row_start, col_start, row_end, col_end] (1-based, inclusive)')
    r0, c0, r1, c1 = (int(v) for v in roi)
    bounds = clamp_bounds((r0, c0), (r1, c1), cube.shape[0], cube.shape[1])
    if not bounds.valid:
        raise ValueError('roi is outside the image')
    return crop_cube(cube, bounds), bounds


def _stats(values):
    arr = np.asarray(values, dtype=float).ravel()
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return {'count': 0}
    return {
        'count': int(arr.size),
        'min': float(arr.min()),
        'max': float(arr.max()),
        'mean': float(arr.mean()),
        'median': float(np.median(arr)),
        'nonzero': int(np.count_nonzero(arr)),
    }


def _spectrum(data, denoise='off', smooth_window=1, row=None, col=None, roi=None):
    cube = _cube_for(data, denoise)
    if row is not None and col is not None:
        r, c = int(row), int(col)
        if not (1 <= r <= cube.shape[0] and 1 <= c <= cube.shape[1]):
            raise ValueError(f'row/col out of range: 1..{cube.shape[0]} / 1..{cube.shape[1]}')
        y = cube[r - 1, c - 1, :].astype(np.float64)
    elif roi is not None:
        sub, _bounds = _roi_cube(cube, roi)
        y = sub.mean(axis=(0, 1), dtype=np.float64)
    else:
        raise ValueError('give either row+col (pixel) or roi [r0,c0,r1,c1]')
    if smooth_window and int(smooth_window) > 1:
        y = hann_smooth(y, int(smooth_window))
    return np.asarray(data.wavelengths, dtype=float), y


def _render_map_png(values, label, units, path, pixel_size_um, colormap, vmin, vmax):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import colormaps as mpl_colormaps
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    preset = export_preset.load()
    background = export_preset.resolve_background(preset)
    foreground = export_preset.resolve_foreground(preset)
    family = preset.get('font_family') or None
    weight = 'bold' if preset.get('bold') else 'normal'
    font_size = preset.get('font_size', 10)
    dpi = preset.get('dpi', 300)
    face = 'none' if background == 'none' else background

    fig = Figure(figsize=(6.6, 5.8), dpi=dpi)
    FigureCanvasAgg(fig)
    fig.set_facecolor(face)
    ax = fig.add_subplot(111)
    shown = np.asarray(values, dtype=float)
    if not np.isfinite(shown).all():
        shown = np.nan_to_num(shown, nan=0.0, posinf=0.0, neginf=0.0)
    rows, cols = shown.shape[:2]
    pixel = float(pixel_size_um) if pixel_size_um and pixel_size_um > 0 else 0.0
    extent = [0, cols * pixel, rows * pixel, 0] if pixel > 0 else [0, cols, rows, 0]
    cmap_name = 'viridis' if (colormap or 'parula') == 'parula' else colormap
    try:
        cmap = mpl_colormaps[cmap_name]
    except KeyError:
        cmap = mpl_colormaps['viridis']
    lo = float(np.min(shown)) if vmin is None else float(vmin)
    hi = float(np.max(shown)) if vmax is None else float(vmax)
    if hi <= lo:
        hi = lo + 1.0
    image = ax.imshow(shown, cmap=cmap, extent=extent, interpolation='nearest',
                      vmin=lo, vmax=hi)
    bar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.03)
    bar.set_label(units or 'Intensity', fontsize=font_size, fontweight=weight,
                  color=foreground, family=family or None)
    bar.ax.tick_params(labelsize=max(4, font_size - 1), colors=foreground)
    for tick in bar.ax.get_yticklabels():
        tick.set_fontweight(weight)
        tick.set_color(foreground)
        if family:
            tick.set_fontfamily(family)
    bar.outline.set_edgecolor(foreground)
    unit_label = '\u00b5m' if pixel > 0 else 'px'
    ax.set_facecolor(face)
    ax.set_xlabel(f'x ({unit_label})', fontsize=font_size, fontweight=weight,
                  color=foreground, family=family or None)
    ax.set_ylabel(f'y ({unit_label})', fontsize=font_size, fontweight=weight,
                  color=foreground, family=family or None)
    ax.set_title(label or 'Mapping', fontsize=font_size + 1, fontweight=weight,
                 color=foreground, family=family or None)
    ax.tick_params(labelsize=max(4, font_size - 1), colors=foreground)
    for tick in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
        tick.set_fontweight(weight)
        tick.set_color(foreground)
        if family:
            tick.set_fontfamily(family)
    for spine in ax.spines.values():
        spine.set_color(foreground)
    if preset.get('grid'):
        ax.grid(True, color=foreground, alpha=0.55, linewidth=0.6, zorder=5)
        ax.set_axisbelow(False)
    else:
        ax.grid(False)
        ax.set_axisbelow(True)
    bar_preset = dict(preset)
    bar_preset['scale_bar'] = dict(preset.get('scale_bar') or {},
                                   color=export_preset.scale_bar_color(preset))
    if pixel > 0:
        export_preset.draw_scale_bar(ax, bar_preset, cols * pixel)
    export_preset.save_figure(fig, str(path), preset)


TOOLS: dict = {}


def tool(name, description, properties, required=None):
    def wrapper(fn):
        TOOLS[name] = {
            'name': name,
            'description': description,
            'inputSchema': {'type': 'object', 'properties': properties,
                            'required': required or [],
                            'additionalProperties': False},
            'handler': fn,
        }
        return fn
    return wrapper


PATH_PROP = {'type': 'string', 'description': 'Path to an ODEMIS CL TIFF (.ome.tiff / .tif).'}
ROI_PROP = {'type': 'array', 'items': {'type': 'integer'}, 'minItems': 4, 'maxItems': 4,
            'description': 'ROI [row_start, col_start, row_end, col_end], 1-based inclusive.'}
BAND_PROP = {'type': 'array', 'items': {'type': 'number'}, 'minItems': 2, 'maxItems': 2,
             'description': 'Band [low, high] in nm (channel index when the file has no wavelength axis).'}


@tool('read_tiff',
      'Open an ODEMIS CL TIFF and summarise it: shape, wavelength axis, pixel size, layers, warnings.',
      {'path': PATH_PROP}, ['path'])
def tool_read_tiff(path):
    data = _load(path)
    rows, cols, bands = data.spectral_cube.shape
    xs = np.asarray(data.wavelengths, dtype=float)
    return {
        'file': str(data.fullpath),
        'rows': int(rows),
        'cols': int(cols),
        'bands': int(bands),
        'wavelength_min': float(xs.min()) if xs.size else None,
        'wavelength_max': float(xs.max()) if xs.size else None,
        'wavelength_count': int(xs.size),
        'axis': 'wavelength' if data.axis_is_wavelength else 'channel',
        'axis_label': data.axis_label,
        'pixel_size_um': float(data.pixel_size_um),
        'mode': data.mode,
        'layers': {
            'survey': data.survey_map is not None,
            'concurrent': data.concurrent_map is not None,
            'preview': data.preview_image is not None,
        },
        'layer_geometry': data.layer_geometry,
        'pages': len(data.page_names),
        'acquisition_date': data.acquisition_date,
        'warnings': list(data.warnings),
    }


@tool('compute_mapping',
      'Compute a per-pixel spectral mapping (intensity, peak_wl, peak_intensity, centroid, band_ratio, '
      'integrated_top, fit_rsquare, fwhm, fwhm_gauss, fwhm_lorentz). Returns statistics and can write a '
      'PNG (current export preset) and/or a .npy array.',
      {'path': PATH_PROP,
       'mode': {'type': 'string', 'enum': MODES,
                'description': 'Mapping mode: ' + ', '.join(MODES)},
       'band': BAND_PROP,
       'ratio_bands': {'type': 'array', 'items': {'type': 'array', 'items': {'type': 'number'}},
                       'description': 'For band_ratio: [[low1, high1], [low2, high2]].'},
       'smooth_window': {'type': 'integer', 'minimum': 1, 'maximum': 25, 'default': 1,
                         'description': 'Hann smoothing window over the spectral axis (1 = off).'},
       'denoise': {'type': 'string', 'enum': DENOISE_MODES, 'default': 'off'},
       'roi': ROI_PROP,
       'colormap': {'type': 'string', 'default': 'parula',
                    'description': 'Colormap for the PNG (parula/viridis/gray/turbo/...).'},
       'vmin': {'type': 'number'},
       'vmax': {'type': 'number'},
       'output_png': {'type': 'string', 'description': 'Optional path for a rendered map PNG.'},
       'output_npy': {'type': 'string', 'description': 'Optional path to save the raw float64 map.'},
       },
      ['path', 'mode'])
def tool_compute_mapping(path, mode, band=None, ratio_bands=None, smooth_window=1,
                         denoise='off', roi=None, colormap='parula', vmin=None, vmax=None,
                         output_png=None, output_npy=None):
    data = _load(path)
    if mode not in MODES:
        raise ValueError(f'Unknown mode {mode!r}; expected one of: ' + ', '.join(MODES))
    cube = _cube_for(data, denoise)
    sub, bounds = _roi_cube(cube, roi)
    shim = SimpleNamespace(wavelengths=data.wavelengths, spectral_cube=sub)
    ratio = None
    if ratio_bands is not None:
        if len(ratio_bands) != 2 or len(ratio_bands[0]) != 2 or len(ratio_bands[1]) != 2:
            raise ValueError('ratio_bands must be [[low1, high1], [low2, high2]]')
        ratio = ((float(ratio_bands[0][0]), float(ratio_bands[0][1])),
                 (float(ratio_bands[1][0]), float(ratio_bands[1][1])))
    band_t = None if band is None else (float(band[0]), float(band[1]))
    values, info = compute_mapping(shim, mode, band_t, ratio_bands=ratio,
                                   smooth_window=int(smooth_window))
    result = {
        'mode': mode,
        'label': info.label,
        'units': info.units,
        'shape': list(values.shape),
        'stats': _stats(values),
    }
    if bounds is not None:
        result['roi'] = [bounds.row_start, bounds.col_start, bounds.row_end, bounds.col_end]
    if output_npy:
        out = Path(output_npy).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        np.save(out, values)
        result['output_npy'] = str(out)
    if output_png:
        out = Path(output_png).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        _render_map_png(values, info.label, info.units, out, data.pixel_size_um,
                        colormap, vmin, vmax)
        result['output_png'] = str(out)
    return result


@tool('get_spectrum',
      'Return the spectrum at one pixel (row+col, 1-based) or the mean spectrum over an ROI. '
      'Includes peak wavelength, centroid and total intensity; can write a CSV.',
      {'path': PATH_PROP,
       'row': {'type': 'integer', 'minimum': 1, 'description': '1-based row of the pixel.'},
       'col': {'type': 'integer', 'minimum': 1, 'description': '1-based column of the pixel.'},
       'roi': ROI_PROP,
       'band': BAND_PROP,
       'smooth_window': {'type': 'integer', 'minimum': 1, 'maximum': 25, 'default': 1},
       'denoise': {'type': 'string', 'enum': DENOISE_MODES, 'default': 'off'},
       'output_csv': {'type': 'string'},
       },
      ['path'])
def tool_get_spectrum(path, row=None, col=None, roi=None, band=None,
                      smooth_window=1, denoise='off', output_csv=None):
    data = _load(path)
    xs, ys = _spectrum(data, denoise, smooth_window, row, col, roi)
    mask = np.isfinite(xs) & np.isfinite(ys)
    if band is not None:
        mask &= (xs >= float(band[0])) & (xs <= float(band[1]))
    xs_out, ys_out = xs[mask], ys[mask]
    total = float(ys_out.sum())
    result = {
        'kind': 'pixel' if (row is not None and col is not None) else 'roi_mean',
        'wavelengths_nm': [float(v) for v in xs_out],
        'intensity': [float(v) for v in ys_out],
        'total': total,
    }
    if xs_out.size:
        peak_index = int(np.argmax(ys_out))
        result['peak_wavelength_nm'] = float(xs_out[peak_index])
        result['peak_intensity'] = float(ys_out[peak_index])
        result['centroid_nm'] = float((xs_out * ys_out).sum() / total) if total > 0 else None
    if output_csv:
        out = Path(output_csv).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, 'w', encoding='utf-8') as handle:
            handle.write('wavelength_nm,intensity\n')
            for x, y in zip(xs_out, ys_out):
                handle.write(f'{x:.4f},{y:.6f}\n')
        result['output_csv'] = str(out)
    return result


@tool('fit_spectrum',
      'Multi-peak Gaussian/Lorentzian fit of a pixel spectrum or an ROI mean spectrum. Returns peaks '
      '(centre, FWHM, amplitude, R2) and overall R2.',
      {'path': PATH_PROP,
       'row': {'type': 'integer', 'minimum': 1},
       'col': {'type': 'integer', 'minimum': 1},
       'roi': ROI_PROP,
       'band': BAND_PROP,
       'model': {'type': 'string', 'enum': ['gaussian', 'lorentzian'], 'default': 'gaussian'},
       'max_peaks': {'type': 'integer', 'minimum': 1, 'maximum': 8, 'default': 4},
       'smooth_window': {'type': 'integer', 'minimum': 1, 'maximum': 25, 'default': 1},
       'denoise': {'type': 'string', 'enum': DENOISE_MODES, 'default': 'off'},
       },
      ['path'])
def tool_fit_spectrum(path, row=None, col=None, roi=None, band=None, model='gaussian',
                      max_peaks=4, smooth_window=1, denoise='off'):
    data = _load(path)
    xs, ys = _spectrum(data, denoise, smooth_window, row, col, roi)
    if band is not None:
        mask = (xs >= float(band[0])) & (xs <= float(band[1]))
        xs, ys = xs[mask], ys[mask]
    fit = fit_multi_peak(xs, ys, model, int(max_peaks))
    peaks = [{'centre_nm': float(p.centre), 'fwhm_nm': float(p.fwhm),
              'amplitude': float(p.amplitude), 'rsquare': float(p.rsquare)}
             for p in fit.peaks]
    return {
        'model': model,
        'valid': bool(fit.valid),
        'rsquare': float(fit.rsquare) if math.isfinite(float(fit.rsquare)) else None,
        'baseline': float(fit.baseline),
        'peaks': peaks,
    }


@tool('fit_trend',
      'Trend fit of paired x/y values. kind: varshni, arrhenius, linear, quadratic, power.',
      {'x': {'type': 'array', 'items': {'type': 'number'}},
       'y': {'type': 'array', 'items': {'type': 'number'}},
       'kind': {'type': 'string', 'enum': ['varshni', 'arrhenius', 'linear', 'quadratic', 'power'],
                'default': 'linear'},
       },
      ['x', 'y'])
def tool_fit_trend(x, y, kind='linear'):
    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    if xa.size != ya.size or xa.size < 2:
        raise ValueError('x and y must have the same length (>= 2)')
    fit = fit_by_kind(xa, ya, kind)
    return {
        'kind': fit.kind,
        'equation': fit.equation,
        'valid': bool(fit.valid),
        'rsquare': float(fit.rsquare) if math.isfinite(float(fit.rsquare)) else None,
        'params': {k: float(v) for k, v in fit.params.items()},
        'detail': list(fit.detail),
    }


@tool('denoise',
      'Apply a denoise mode to the cube and report the statistics (mean/max change, % samples altered).',
      {'path': PATH_PROP,
       'mode': {'type': 'string', 'enum': DENOISE_MODES, 'default': 'pca4'},
       },
      ['path', 'mode'])
def tool_denoise(path, mode='pca4'):
    if mode == 'off':
        raise ValueError('pick a denoise mode: ' + ', '.join(m for m in DENOISE_MODES if m != 'off'))
    data = _load(path)
    cube, label, explained = apply_denoise(data.spectral_cube, mode)
    stats = denoise_statistics(data.spectral_cube, cube)
    return {
        'mode': mode,
        'label': label,
        'explained_variance': None if explained is None else [float(v) for v in explained],
        'stats': stats,
    }


@tool('export_ome_tiff',
      'Write the spectral cube (optionally an ROI crop) as a cropped OME-TIFF.',
      {'path': PATH_PROP,
       'output': {'type': 'string'},
       'roi': ROI_PROP,
       'denoise': {'type': 'string', 'enum': DENOISE_MODES, 'default': 'off'},
       },
      ['path', 'output'])
def tool_export_ome_tiff(path, output, roi=None, denoise='off'):
    data = _load(path)
    cube = _cube_for(data, denoise)
    sub, _bounds = _roi_cube(cube, roi)
    out = Path(output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    pixel = float(data.pixel_size_um) if data.pixel_size_um and data.pixel_size_um > 0 else 0.02
    summary = write_cropped_tiff(out, sub, data.wavelengths, pixel_size_um=pixel)
    return {
        'output': str(out),
        'pages': int(summary.pages),
        'size_bytes': int(summary.size_bytes),
        'warnings': list(summary.warnings),
    }


@tool('get_preset',
      'Return the current map export preset (background, font, dpi, scale bar, grid...).',
      {})
def tool_get_preset():
    return export_preset.load()


def _result(msg_id, result):
    return {'jsonrpc': '2.0', 'id': msg_id, 'result': result}


def _error(msg_id, code, message):
    return {'jsonrpc': '2.0', 'id': msg_id, 'error': {'code': code, 'message': message}}


def handle_message(message):
    method = message.get('method')
    msg_id = message.get('id')
    params = message.get('params') or {}
    if method == 'initialize':
        version = params.get('protocolVersion') or PROTOCOL_VERSION
        return _result(msg_id, {
            'protocolVersion': version,
            'capabilities': {'tools': {}},
            'serverInfo': {'name': SERVER_NAME, 'version': SERVER_VERSION},
        })
    if method in ('notifications/initialized', 'notifications/cancelled'):
        return None
    if method == 'ping':
        return _result(msg_id, {})
    if method == 'tools/list':
        tools = [{'name': t['name'], 'description': t['description'],
                  'inputSchema': t['inputSchema']} for t in TOOLS.values()]
        return _result(msg_id, {'tools': tools})
    if method == 'tools/call':
        name = params.get('name')
        arguments = params.get('arguments') or {}
        entry = TOOLS.get(name)
        if entry is None:
            return _error(msg_id, -32602, f'Unknown tool: {name}')
        try:
            payload = entry['handler'](**arguments)
            text = json.dumps(_plain(payload), ensure_ascii=False)
            return _result(msg_id, {'content': [{'type': 'text', 'text': text}], 'isError': False})
        except Exception as error:
            text = f'{type(error).__name__}: {error}'
            return _result(msg_id, {'content': [{'type': 'text', 'text': text}], 'isError': True})
    if msg_id is None:
        return None
    return _error(msg_id, -32601, f'Method not found: {method}')


def serve(stdin=None, stdout=None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except Exception as error:
            stdout.write(json.dumps(_error(None, -32700, f'Parse error: {error}')) + '\n')
            stdout.flush()
            continue
        if not isinstance(message, dict):
            continue
        response = handle_message(message)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + '\n')
            stdout.flush()
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if hasattr(sys.stdin, 'reconfigure'):
        try:
            sys.stdin.reconfigure(encoding='utf-8')
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    if '--list' in argv:
        summary = [{'name': t['name'], 'description': t['description']} for t in TOOLS.values()]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    if '--call' in argv:
        index = argv.index('--call')
        if index + 1 >= len(argv):
            print('usage: mcp_server.py --call TOOL [JSON]', file=sys.stderr)
            return 2
        name = argv[index + 1]
        raw = argv[index + 2] if index + 2 < len(argv) else '{}'
        arguments = json.loads(raw)
        entry = TOOLS.get(name)
        if entry is None:
            print(f'Unknown tool: {name}', file=sys.stderr)
            return 2
        try:
            print(json.dumps(_plain(entry['handler'](**arguments)), ensure_ascii=False, indent=2))
            return 0
        except Exception as error:
            print(f'{type(error).__name__}: {error}', file=sys.stderr)
            return 1
    if '--version' in argv:
        print(f'{SERVER_NAME} {SERVER_VERSION}')
        return 0
    return serve()


if __name__ == '__main__':
    raise SystemExit(main())
