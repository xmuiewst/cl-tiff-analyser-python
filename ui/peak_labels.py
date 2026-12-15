from __future__ import annotations

import numpy as np

PALETTE = ('#ffd166', '#06d6a0', '#ef476f', '#118ab2', '#c77dff')
PLATE = '#0b1016'
PLATE_ALPHA = 0.85


def peak_label_anchors(x, y, peaks, baseline, span, base, height, ceiling=None):
    """Anchor for each peak label: the highest of the peak and of the curve under it."""
    ordered = sorted(peaks, key=lambda p: p.centre)
    anchors = []
    previous = None
    level = 0
    limit = base + height * 1.02
    for peak in ordered:
        if previous is not None and (peak.centre - previous) < span * 0.10:
            level = (level + 1) % 3
        else:
            level = 0
        previous = peak.centre
        window = (x >= peak.centre - span * 0.09) & (x <= peak.centre + span * 0.09)
        curve = float(np.max(y[window])) if bool(np.any(window)) else 0.0
        if ceiling is not None:
            bright = float(np.max(ceiling[window])) if bool(np.any(window)) else 0.0
            curve = max(curve, bright)
        floor = max(float(peak.amplitude + baseline), curve)
        anchor = floor + height * (0.02 + 0.11 * level)
        anchors.append((float(peak.centre), float(min(anchor, limit))))
    return anchors
