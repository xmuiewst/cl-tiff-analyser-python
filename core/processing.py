from __future__ import annotations
import numpy as np
from scipy.signal import savgol_filter

DENOISE_OPTIONS: list[tuple[str, str]] = [
    ('off', 'Off'),
    ('sg11', 'Savitzky-Golay 11 pt'),
    ('sg21', 'Savitzky-Golay 21 pt'),
    ('pca4', 'PCA 4 components'),
    ('pca8', 'PCA 8 components'),
    ('pca16', 'PCA 16 components'),
]
SMOOTHING_OPTIONS: list[tuple[int, str]] = [
    (1, 'None'),
    (5, '5 pt'),
    (9, '9 pt'),
    (15, '15 pt'),
    (25, '25 pt'),
]

def hann_kernel(window: int) -> np.ndarray | None:
    if not window or window <= 1:
        return None
    size = int(window)
    if size % 2 == 0:
        size += 1
    kernel = np.hanning(size)
    total = kernel.sum()
    if total <= 0:
        return None
    return kernel / total

def hann_smooth(values: np.ndarray, window: int) -> np.ndarray:
    kernel = hann_kernel(window)
    array = np.asarray(values, dtype=float)
    if kernel is None or array.size < kernel.size:
        return array
    return np.convolve(array, kernel, mode='same')

def savitzky_golay(values: np.ndarray, window: int = 11, order: int = 3) -> np.ndarray:
    array = np.asarray(values, dtype=float).ravel()
    size = int(window)
    if size % 2 == 0:
        size += 1
    if size <= order:
        return array.copy()
    if size >= array.size:
        size = array.size - 1 if array.size % 2 == 0 else array.size
        if size <= order:
            return array.copy()
    try:
        return savgol_filter(array, size, order, mode='interp')
    except Exception:
        return array.copy()

def pca_denoise(cube: np.ndarray, components: int) -> tuple[np.ndarray, np.ndarray]:
    rows, cols, bands = cube.shape
    matrix = cube.reshape(rows * cols, bands).astype(np.float64)
    mean = matrix.mean(axis=0, keepdims=True)
    matrix -= mean
    centred = matrix
    keep = max(1, min(int(components), min(centred.shape)))
    q = min(bands, keep + 10)
    rng = np.random.default_rng(0)
    omega = rng.standard_normal((bands, q))
    Y = centred @ omega
    for _ in range(2):
        Y = centred @ (centred.T @ Y)
    Q, _ = np.linalg.qr(Y)
    B = Q.T @ centred
    Ub, s, vt = np.linalg.svd(B, full_matrices=False)
    u = Q @ Ub
    total_variance = float(np.einsum('ij,ij->', centred, centred))
    explained = (s[:keep] ** 2) / total_variance if total_variance > 0 else np.zeros(keep)
    out = np.empty((rows * cols, bands), dtype=np.uint16)
    high = np.iinfo(np.uint16).max
    step = 8192
    for a in range(0, rows * cols, step):
        b = min(rows * cols, a + step)
        block = (u[a:b, :keep] * s[:keep]) @ vt[:keep, :] + mean
        np.clip(block, 0, high, out=block)
        out[a:b] = block.astype(np.uint16)
    return out.reshape(rows, cols, bands), explained

def apply_denoise(cube: np.ndarray, mode: str) -> tuple[np.ndarray, str, np.ndarray | None]:
    if mode == 'off':
        return cube.copy(), 'Off', None
    if mode in ('sg11', 'sg21'):
        window = 11 if mode == 'sg11' else 21
        rows, cols, bands = cube.shape
        out = np.empty_like(cube)
        if bands <= window + 1:
            return cube.copy(), f'Savitzky-Golay {window} pt', None
        high = np.iinfo(np.uint16).max
        step = 64
        for a in range(0, rows, step):
            b = min(rows, a + step)
            block = cube[a:b].astype(np.float64)
            filtered = savgol_filter(block, window, 3, axis=2, mode='interp')
            np.clip(filtered, 0, high, out=filtered)
            out[a:b] = filtered.astype(np.uint16)
        return out, f'Savitzky-Golay {window} pt', None
    components = 8
    if mode == 'pca4':
        components = 4
    elif mode == 'pca16':
        components = 16
    denoised, explained = pca_denoise(cube, components)
    label = f'PCA {components} comp ({100.0 * explained.sum():.2f}% var)'
    return denoised, label, explained

def denoise_statistics(original: np.ndarray, processed: np.ndarray) -> dict[str, float]:
    total = 0.0
    count = 0
    peak = 0.0
    changed = 0
    rows = original.shape[0]
    step = max(1, int(8_000_000 // max(1, original.shape[1] * original.shape[2])))
    for a in range(0, rows, step):
        b = min(rows, a + step)
        delta = np.abs(processed[a:b].astype(np.float64) - original[a:b].astype(np.float64))
        total += float(delta.sum())
        count += delta.size
        peak = max(peak, float(delta.max()))
        changed += int(np.count_nonzero(delta))
    return {
        'mean_delta': total / count if count else 0.0,
        'max_delta': peak,
        'changed_pct': 100.0 * changed / count if count else 0.0,
    }
