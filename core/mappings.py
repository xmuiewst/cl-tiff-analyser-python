from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Callable
import os
import numpy as np
from .fitting import batch_nonlinear_fit

MAPPING_MODES: list[tuple[str, str]] = [
    ('intensity', 'Intensity'),
    ('peak_wl', 'Peak WL'),
    ('peak_intensity', 'Peak Int'),
    ('centroid', 'Centroid'),
    ('band_ratio', 'Ratio'),
    ('integrated_top', 'Integ'),
    ('fit_rsquare', 'R2'),
]
FWHM_METHODS: list[tuple[str, str]] = [
    ('fwhm', 'Half-max'),
    ('fwhm_gauss', 'Gaussian'),
    ('fwhm_lorentz', 'Lorentzian'),
]
BAND_DEPENDENT_MODES = {'intensity', 'band_ratio'}

@dataclass
class MappingInfo:
    kind: str
    label: str
    units: str
    lower: float = float('nan')
    upper: float = float('nan')

def half_max_width(x: np.ndarray, y: np.ndarray) -> float:
    if y.size < 3:
        return 0.0
    peak_index = int(np.argmax(y))
    peak_value = float(y[peak_index])
    floor = float(np.percentile(y, 5))
    half_level = floor + 0.5 * (peak_value - floor)
    if peak_value <= half_level:
        return 0.0
    left = peak_index
    while left > 0 and y[left] > half_level:
        left -= 1
    right = peak_index
    while right < y.size - 1 and y[right] > half_level:
        right += 1
    if left == 0 and y[0] > half_level:
        return 0.0
    if right == y.size - 1 and y[-1] > half_level:
        return 0.0
    def crossing(i0: int, i1: int) -> float:
        y0, y1 = float(y[i0]), float(y[i1])
        if y1 == y0:
            return float(x[i1])
        fraction = (half_level - y0) / (y1 - y0)
        return float(x[i0] + fraction * (x[i1] - x[i0]))
    left_cross = crossing(left, left + 1) if left + 1 < y.size else float(x[left])
    right_cross = crossing(right - 1, right) if right - 1 >= 0 else float(x[right])
    width = right_cross - left_cross
    return float(width) if np.isfinite(width) and width > 0 else 0.0

def batch_half_max_width(x: np.ndarray, Y: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    if Y.ndim == 1:
        Y = Y[None, :]
    N, K = Y.shape
    if K < 3:
        return np.zeros(N, dtype=float)
    ar = np.arange(N)
    peak_index = np.argmax(Y, axis=1)
    peak_value = Y[ar, peak_index]
    floor = np.percentile(Y, 5, axis=1)
    half = floor + 0.5 * (peak_value - floor)
    above = Y > half[:, None]
    idx = np.arange(K)[None, :]
    not_above = ~above
    cand_left = np.where(not_above & (idx <= peak_index[:, None]), idx, -1)
    left = np.maximum(cand_left.max(axis=1), 0)
    cand_right = np.where(not_above & (idx >= peak_index[:, None]), idx, K)
    right = np.minimum(cand_right.min(axis=1), K - 1)
    bad = (peak_value <= half) | ((left == 0) & above[:, 0]) | ((right == K - 1) & above[:, K - 1])
    l0 = left
    l1 = np.minimum(left + 1, K - 1)
    y_l0 = Y[ar, l0]
    y_l1 = Y[ar, l1]
    den_l = y_l1 - y_l0
    frac_l = (half - y_l0) / np.where(den_l != 0, den_l, 1.0)
    left_cross = np.where(den_l != 0, x[l0] + frac_l * (x[l1] - x[l0]), x[l1])
    r1 = right
    r0 = np.maximum(right - 1, 0)
    y_r0 = Y[ar, r0]
    y_r1 = Y[ar, r1]
    den_r = y_r1 - y_r0
    frac_r = (half - y_r0) / np.where(den_r != 0, den_r, 1.0)
    right_cross = np.where(den_r != 0, x[r0] + frac_r * (x[r1] - x[r0]), x[r1])
    width = right_cross - left_cross
    return np.where(bad | ~np.isfinite(width) | (width <= 0), 0.0, width)

class OperationCancelled(Exception):
    pass


def _smooth_block(Y: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    margin = kernel.size // 2
    width = Y.shape[1]
    pad = np.pad(Y, ((0, 0), (margin, margin)), mode='constant')
    out = np.zeros_like(Y)
    for k in range(kernel.size):
        out += kernel[k] * pad[:, k:k + width]
    return out

def _smoothing_kernel(smooth_window: int):
    if not smooth_window or smooth_window <= 1:
        return None
    size = int(smooth_window)
    if size % 2 == 0:
        size += 1
    kernel = np.hanning(size)
    return kernel / kernel.sum()

def _batch_half_max_map(x: np.ndarray, cube: np.ndarray, smooth_window: int = 1,
                        progress: Callable[[int, int], bool] | None = None) -> np.ndarray:
    rows, cols, bands = cube.shape
    out = np.zeros((rows, cols), dtype=float)
    if bands < 3 or rows == 0 or cols == 0:
        return out
    kernel = _smoothing_kernel(smooth_window)
    total = rows * cols
    flat = cube.reshape(total, bands)
    chunk = 8192
    out_flat = np.zeros(total, dtype=float)
    for a in range(0, total, chunk):
        b = min(total, a + chunk)
        block = flat[a:b].astype(np.float64)
        if kernel is not None:
            block = _smooth_block(block, kernel)
        out_flat[a:b] = batch_half_max_width(x, block)
        if progress is not None and progress(min(rows, b // cols), rows):
            raise OperationCancelled('Mapping cancelled by user')
    return out_flat.reshape(rows, cols)

def _batch_fit_map(x: np.ndarray, cube: np.ndarray, model: str, field: str,
                   smooth_window: int = 1,
                   progress: Callable[[int, int], bool] | None = None) -> np.ndarray:
    rows, cols, bands = cube.shape
    out = np.zeros((rows, cols), dtype=float)
    if bands < 8 or rows == 0 or cols == 0:
        return out
    kernel = _smoothing_kernel(smooth_window)
    total = rows * cols
    flat = cube.reshape(total, bands)
    chunk = 512
    ranges = [(a, min(total, a + chunk)) for a in range(0, total, chunk)]
    workers = min(8, os.cpu_count() or 1, len(ranges))
    out_flat = np.zeros(total, dtype=float)

    def work(a: int, b: int):
        block = flat[a:b].astype(np.float64)
        if kernel is not None:
            block = _smooth_block(block, kernel)
        centre, width, amp, base, rsq, valid = batch_nonlinear_fit(x, block, model)
        values = width if field == 'width' else rsq
        return a, b, np.where(valid, values, 0.0)

    done_px = 0
    pool = ThreadPoolExecutor(max_workers=workers)
    futures = []
    try:
        futures = [pool.submit(work, a, b) for a, b in ranges]
        for future in as_completed(futures):
            a, b, block = future.result()
            out_flat[a:b] = block
            done_px += b - a
            done_rows = min(rows, done_px // cols)
            if progress is not None and progress(done_rows, rows):
                raise OperationCancelled('Mapping cancelled by user')
    except BaseException:
        for future in futures:
            future.cancel()
        raise
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    return out_flat.reshape(rows, cols)

def _sum_band(cube: np.ndarray, mask: np.ndarray) -> np.ndarray:
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return np.zeros(cube.shape[:2], dtype=np.float64)
    if idx[-1] - idx[0] + 1 == idx.size:
        return cube[:, :, idx[0]:idx[-1] + 1].sum(axis=2, dtype=np.float64)
    return cube[:, :, mask].sum(axis=2, dtype=np.float64)

def build_band_cumsum(cube: np.ndarray) -> np.ndarray:
    """Running sum along the spectral axis so any band sum is a subtraction."""
    depth = cube.shape[2]
    zeros = np.zeros(cube.shape[:2] + (1,), dtype=np.float64)
    return np.concatenate([zeros, np.cumsum(cube.astype(np.float64), axis=2)], axis=2)


def compute_mapping(data, mode: str, band: tuple[float, float] | None = None,
                    ratio_bands: tuple[tuple[float, float], tuple[float, float]] | None = None,
                    smooth_window: int = 1,
                    progress: Callable[[int, int], bool] | None = None,
                    cumsum: np.ndarray | None = None,
                    ) -> tuple[np.ndarray, MappingInfo]:
    x = np.asarray(data.wavelengths, dtype=float)
    cube = data.spectral_cube
    if band is None:
        band = (float(x.min()), float(x.max()))
    low, high = float(min(band)), float(max(band))
    in_band = (x >= low) & (x <= high)
    if not in_band.any():
        in_band = np.ones_like(x, dtype=bool)
    if mode == 'intensity':
        if cumsum is not None:
            indices = np.flatnonzero(in_band)
            if indices.size:
                values = (cumsum[:, :, indices[-1] + 1] - cumsum[:, :, indices[0]])
            else:
                values = np.zeros(cube.shape[:2], dtype=np.float64)
        else:
            values = _sum_band(cube, in_band)
        return values, MappingInfo('intensity',
                                   f'Band Intensity ({round(low)}-{round(high)} nm)', 'counts')
    if mode == 'integrated_top':
        values = cube.sum(axis=2, dtype=np.float64)
        return values, MappingInfo('integrated', 'Integrated Counts (full band)', 'counts')
    if mode == 'band_ratio':
        if ratio_bands is None:
            mid = 0.5 * (low + high)
            ratio_bands = ((low, mid), (mid, high))
        (a0, a1), (b0, b1) = ratio_bands
        mask_a = (x >= a0) & (x <= a1)
        mask_b = (x >= b0) & (x <= b1)
        if not mask_a.any() or not mask_b.any():
            return np.zeros(cube.shape[:2]), MappingInfo('ratio', 'Band Ratio', 'ratio')
        if cumsum is not None:
            ia = np.flatnonzero(mask_a)
            ib = np.flatnonzero(mask_b)
            sum_a = (cumsum[:, :, ia[-1] + 1] - cumsum[:, :, ia[0]]) if ia.size else 0.0
            sum_b = (cumsum[:, :, ib[-1] + 1] - cumsum[:, :, ib[0]]) if ib.size else 0.0
        else:
            sum_a = _sum_band(cube, mask_a)
            sum_b = _sum_band(cube, mask_b)
        with np.errstate(divide='ignore', invalid='ignore'):
            values = np.where(sum_b > 0, sum_a / sum_b, 0.0)
        return values, MappingInfo('ratio',
                                   f'Band Ratio {round(a0)}-{round(a1)} / {round(b0)}-{round(b1)}',
                                   'ratio')
    if mode == 'peak_wl':
        indices = np.argmax(cube, axis=2)
        values = x[indices]
        return values, MappingInfo('peak_wl', 'Peak Wavelength', 'nm',
                                   float(x.min()), float(x.max()))
    if mode == 'peak_intensity':
        values = cube.max(axis=2).astype(np.float64)
        return values, MappingInfo('peak_intensity', 'Peak Intensity', 'counts')
    if mode == 'centroid':
        rows, cols, bands = cube.shape
        total = cube.sum(axis=2, dtype=np.float64)
        weighted = np.zeros((rows, cols), dtype=np.float64)
        step = max(1, int(4_000_000 // max(1, cols * bands)))
        for a in range(0, rows, step):
            b = min(rows, a + step)
            block = cube[a:b].astype(np.float64)
            weighted[a:b] = (block * x).sum(axis=2)
        with np.errstate(divide='ignore', invalid='ignore'):
            values = np.where(total > 0, weighted / total, 0.0)
        return values, MappingInfo('centroid', 'Spectral Centroid', 'nm',
                                   float(x.min()), float(x.max()))
    if mode in ('fwhm', 'fwhm_gauss', 'fwhm_lorentz'):
        if mode == 'fwhm':
            values = _batch_half_max_map(x, cube, smooth_window, progress)
            return values, MappingInfo('fwhm', 'FWHM (half-maximum)', 'nm')
        model = 'gaussian' if mode == 'fwhm_gauss' else 'lorentzian'
        values = _batch_fit_map(x, cube, model, 'width', smooth_window, progress)
        label = 'FWHM (Gaussian fit)' if model == 'gaussian' else 'FWHM (Lorentzian fit)'
        return values, MappingInfo('fwhm_fit', label, 'nm')
    if mode == 'fit_rsquare':
        values = _batch_fit_map(x, cube, 'gaussian', 'rsquare', smooth_window, progress)
        return values, MappingInfo('rsquare', 'Gaussian Fit R2', '', 0.0, 1.0)
    raise ValueError(f'Unknown mapping mode: {mode}')

def is_band_dependent(mode: str) -> bool:
    return mode in BAND_DEPENDENT_MODES

def is_fwhm_mode(mode: str) -> bool:
    return mode in {'fwhm', 'fwhm_gauss', 'fwhm_lorentz'}