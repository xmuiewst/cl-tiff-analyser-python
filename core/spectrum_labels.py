from __future__ import annotations

import numpy as np

PALETTE = ('#ffd166', '#06d6a0', '#ef476f', '#118ab2', '#c77dff')
PLATE = '#0b1016'
PLATE_ALPHA = 0.85


def label_height_units(axes, font_size: float, lines: int = 2) -> float:
    """Height of a two-line label in data units, so stacking keeps them apart."""
    figure = axes.figure
    height_pt = max(axes.get_position().height * figure.get_figheight() * 72.0, 1.0)
    low, high = axes.get_ylim()
    return abs(high - low) * (lines * font_size * 1.35) / height_pt


def peak_label_anchors(x, y, peaks, baseline, span, base, height, ceiling=None, step=None):
    """Anchor for each peak label: the highest of the peak and of the curve under it."""
    ordered = sorted(peaks, key=lambda p: p.centre)
    anchors = []
    gap = height * 0.11 if step is None else max(step, height * 0.04)
    reach = span * 0.16
    for peak in ordered:
        window = (x >= peak.centre - span * 0.09) & (x <= peak.centre + span * 0.09)
        curve = float(np.max(y[window])) if bool(np.any(window)) else 0.0
        if ceiling is not None:
            bright = float(np.max(ceiling[window])) if bool(np.any(window)) else 0.0
            curve = max(curve, bright)
        floor = max(float(peak.amplitude + baseline), curve)
        anchor = floor + height * 0.02
        for previous_x, previous_y in anchors:
            if abs(peak.centre - previous_x) < reach and anchor < previous_y + gap:
                anchor = previous_y + gap
        anchors.append((float(peak.centre), float(anchor)))
    return anchors
