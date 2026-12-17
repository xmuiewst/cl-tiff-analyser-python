from __future__ import annotations
import math
import numpy as np
from PyQt6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (QColor, QIcon, QImage, QLinearGradient, QMouseEvent,
                         QPainter, QPen, QPixmap, QPolygonF)
from PyQt6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib import colormaps
from matplotlib.figure import Figure
from .theme import plot_background

_LUT_CACHE: dict[str, np.ndarray] = {}

def _colormap_lut(colormap: str) -> np.ndarray:
    cached = _LUT_CACHE.get(colormap)
    if cached is not None:
        return cached
    key = 'viridis' if colormap == 'parula' else colormap
    try:
        cmap = colormaps[key]
    except KeyError:
        cmap = colormaps['gray']
    lut = (np.asarray(cmap(np.linspace(0.0, 1.0, 256)))[:, :3] * 255.0).astype(np.uint8)
    _LUT_CACHE[colormap] = lut
    return lut

def render_scalar(values: np.ndarray, colormap: str = 'gray',
                  vmin: float | None = None,
                  vmax: float | None = None) -> np.ndarray:
    data = np.asarray(values, dtype=float)
    if not np.isfinite(data).all():
        data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
    low = float(data.min()) if vmin is None else float(vmin)
    high = float(data.max()) if vmax is None else float(vmax)
    if high <= low:
        low = float(data.min())
        high = float(data.max())
    if high > low:
        scaled = (data - low) * (255.0 / (high - low))
    else:
        scaled = np.zeros_like(data)
    indices = np.clip(scaled, 0.0, 255.0).astype(np.uint8)
    return _colormap_lut(colormap)[indices]

def _short(value: float) -> str:
    magnitude = abs(value)
    if magnitude >= 1e6:
        return f'{value / 1e6:.2f}M'
    if magnitude >= 1e3:
        return f'{value / 1e3:.1f}k'
    if magnitude >= 100:
        return f'{value:.0f}'
    if magnitude >= 1:
        return f'{value:.2f}'
    return f'{value:.3g}'

class ImageView(QWidget):
    pixelClicked = pyqtSignal(int, int)
    roiCornerPicked = pyqtSignal(int, int)
    measurePicked = pyqtSignal(int, int)
    measureCompleted = pyqtSignal(int, int, int, int)
    roiConfirmed = pyqtSignal(int, int, int, int)
    roiCancelled = pyqtSignal()
    lineScanCompleted = pyqtSignal(int, int, int, int)
    measureSelected = pyqtSignal(int)
    measureDeleted = pyqtSignal(int)
    measureMoved = pyqtSignal(int, int, int, int, int)
    measureRotated = pyqtSignal(int, int)
    measureLabelMoved = pyqtSignal(int, float, float)
    activated = pyqtSignal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._shape = (0, 0)
        self._marker = None
        self._roi = None
        self._pending_corner = None
        self._pending_roi = None
        self._roi_drag_mode = None
        self._roi_drag_origin = None
        self._roi_drag_rect = None
        self._roi_before_drag = None
        self._pick_mode = 'pixel'
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._origin = QPointF(0, 0)
        self._scale = 1.0
        self._vmin = 0.0
        self._vmax = 1.0
        self._colormap = 'gray'
        self._show_bar = True
        self._scan_line = None
        self._measures: list = []
        self._drag_start = None
        self._drag_current = None
        self._label_drag = None
        self._label_hits: list = []
        self._selected_measure = None
        self._measure_drag = None
        self._scale_bar = None
        self._pixel_um = 0.0
        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setMinimumSize(220, 180)
        self._label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._label.installEventFilter(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)
    @staticmethod
    def _draw_arrow(painter: QPainter, p0: QPointF, p1: QPointF, colour: QColor,
                    width: float = 2.0) -> None:
        dx = p1.x() - p0.x()
        dy = p1.y() - p0.y()
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return
        pen = QPen(colour)
        pen.setWidthF(width)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(p0, p1)
        head = min(14.0, max(6.0, length * 0.25))
        angle = math.atan2(dy, dx)
        spread = math.radians(24.0)
        for sign in (-1.0, 1.0):
            hx = p1.x() - head * math.cos(angle + sign * spread)
            hy = p1.y() - head * math.sin(angle + sign * spread)
            painter.drawLine(p1, QPointF(hx, hy))

    def set_pick_mode(self, mode: str) -> None:
        if mode != 'roi' and self._pending_roi is not None:
            self.clear_pending_roi()
        self._pick_mode = mode
        if mode == 'roi':
            self.setFocus()

    def set_colour_bar_visible(self, on: bool) -> None:
        self._show_bar = on
    def clear(self, placeholder: str = '') -> None:
        self._pixmap = None
        self._shape = (0, 0)
        self._marker = None
        self._roi = None
        self._pending_corner = None
        self._pending_roi = None
        self._roi_drag_mode = None
        self._roi_drag_origin = None
        self._roi_drag_rect = None
        self._roi_before_drag = None
        self._scan_line = None
        self._measures = []
        self._selected_measure = None
        self._measure_drag = None
        self._drag_start = None
        self._drag_current = None
        self._label.clear()
        if placeholder:
            self._label.setText(placeholder)
            self._label.setStyleSheet(
                'color: palette(mid); font-size: 11pt; padding: 20px;')
    def set_roi(self, bounds) -> None:
        if bounds is None:
            self._roi = None
        elif hasattr(bounds, 'row_start'):
            self._roi = ((bounds.row_start, bounds.col_start),
                         (bounds.row_end, bounds.col_end))
        else:
            self._roi = ((bounds[0], bounds[1]), (bounds[2], bounds[3]))
        self._redraw()
    def set_pending_corner(self, row: int | None, col: int | None) -> None:
        self._pending_corner = None if row is None else (row, col)
        self._redraw()

    def clear_pending_roi(self) -> None:
        had = self._pending_roi is not None or self._roi_drag_mode is not None
        self._pending_roi = None
        self._roi_drag_mode = None
        self._roi_drag_origin = None
        self._roi_drag_rect = None
        self._roi_before_drag = None
        if had:
            self._redraw()

    def pending_roi_bounds(self):
        if self._pending_roi is None:
            return None
        x0, y0, x1, y1 = self._pending_roi
        rows, cols = self._shape
        if not rows or not cols:
            return None
        c0 = max(1, min(cols, int(np.floor(min(x0, x1))) + 1))
        c1 = max(1, min(cols, int(np.ceil(max(x0, x1)))))
        r0 = max(1, min(rows, int(np.floor(min(y0, y1))) + 1))
        r1 = max(1, min(rows, int(np.ceil(max(y0, y1)))))
        if c1 < c0 or r1 < r0:
            return None
        return r0, c0, r1, c1

    def _screen_to_image(self, position):
        if self._scale <= 0:
            return None
        cols, rows = float(self._shape[1]), float(self._shape[0])
        x = (position.x() - self._origin.x()) / self._scale
        y = (position.y() - self._origin.y()) / self._scale
        return max(0.0, min(cols, x)), max(0.0, min(rows, y))

    def _image_to_screen(self, x: float, y: float) -> QPointF:
        return QPointF(self._origin.x() + x * self._scale,
                       self._origin.y() + y * self._scale)

    def _roi_screen_rect(self, rect=None) -> QRectF:
        x0, y0, x1, y1 = self._pending_roi if rect is None else rect
        return QRectF(self._image_to_screen(min(x0, x1), min(y0, y1)),
                      self._image_to_screen(max(x0, x1), max(y0, y1)))

    @staticmethod
    def _roi_handle_points(rect: QRectF):
        cx = (rect.left() + rect.right()) / 2.0
        cy = (rect.top() + rect.bottom()) / 2.0
        return [(rect.left(), rect.top()), (cx, rect.top()), (rect.right(), rect.top()),
                (rect.right(), cy), (rect.right(), rect.bottom()), (cx, rect.bottom()),
                (rect.left(), rect.bottom()), (rect.left(), cy)]

    def _roi_handle_at(self, position):
        if self._pending_roi is None:
            return None
        rect = self._roi_screen_rect()
        left, right, top, bottom = rect.left(), rect.right(), rect.top(), rect.bottom()
        cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
        candidates = (('nw', left, top), ('ne', right, top), ('se', right, bottom),
                      ('sw', left, bottom), ('n', cx, top), ('e', right, cy),
                      ('s', cx, bottom), ('w', left, cy))
        best = None
        best_d = 8.0
        for name, hx, hy in candidates:
            d = max(abs(position.x() - hx), abs(position.y() - hy))
            if d <= best_d:
                best = name
                best_d = d
        return best

    def _in_image(self, position) -> bool:
        if self._pixmap is None or self._scale <= 0:
            return False
        x0 = self._origin.x()
        y0 = self._origin.y()
        x1 = x0 + self._shape[1] * self._scale
        y1 = y0 + self._shape[0] * self._scale
        return x0 <= position.x() <= x1 and y0 <= position.y() <= y1

    def _roi_inside(self, position) -> bool:
        if self._pending_roi is None:
            return False
        return self._roi_screen_rect().contains(position)

    def _roi_mouse_press(self, position) -> None:
        self.setFocus()
        handle = self._roi_handle_at(position)
        if handle is not None:
            self._roi_drag_mode = handle
            point = self._screen_to_image(position)
            self._roi_drag_origin = point
            self._roi_drag_rect = list(self._pending_roi)
            return
        if self._roi_inside(position):
            self._roi_drag_mode = 'move'
            self._roi_drag_origin = self._screen_to_image(position)
            self._roi_drag_rect = list(self._pending_roi)
            return
        if not self._in_image(position):
            return
        point = self._screen_to_image(position)
        if point is None:
            return
        self._roi_drag_mode = 'new'
        self._roi_drag_origin = point
        self._roi_drag_rect = None
        self._roi_before_drag = list(self._pending_roi) if self._pending_roi is not None else None
        self._pending_roi = [point[0], point[1], point[0], point[1]]
        self._redraw()

    def _roi_apply_drag(self, point) -> None:
        if self._roi_drag_mode is None or self._roi_drag_origin is None:
            return
        x, y = point
        cols, rows = float(self._shape[1]), float(self._shape[0])
        mode = self._roi_drag_mode
        if mode == 'new':
            ox, oy = self._roi_drag_origin
            self._pending_roi = [min(ox, x), min(oy, y), max(ox, x), max(oy, y)]
        elif mode == 'move':
            ox, oy = self._roi_drag_origin
            x0, y0, x1, y1 = self._roi_drag_rect
            dx = max(-x0, min(cols - x1, x - ox))
            dy = max(-y0, min(rows - y1, y - oy))
            self._pending_roi = [x0 + dx, y0 + dy, x1 + dx, y1 + dy]
        elif mode in ('nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w'):
            x0, y0, x1, y1 = self._roi_drag_rect
            if 'w' in mode:
                x0 = max(0.0, min(x, x1 - 1.0))
            if 'e' in mode:
                x1 = min(cols, max(x, x0 + 1.0))
            if 'n' in mode:
                y0 = max(0.0, min(y, y1 - 1.0))
            if 's' in mode:
                y1 = min(rows, max(y, y0 + 1.0))
            self._pending_roi = [x0, y0, x1, y1]

    def _roi_hover_cursor(self, position) -> None:
        handle = self._roi_handle_at(position)
        if handle in ('nw', 'se'):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif handle in ('ne', 'sw'):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif handle in ('n', 's'):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        elif handle in ('e', 'w'):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif self._roi_inside(position):
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            self.unsetCursor()
    def set_scan_line(self, start=None, end=None) -> None:
        if start is None:
            self._scan_line = None
        elif end is None:
            self._scan_line = (start, start)
        else:
            self._scan_line = (start, end)
        self._redraw()
    def set_marker(self, row: int | None, col: int | None) -> None:
        self._marker = None if row is None else (row, col)
        self._redraw()

    def set_scale_bar(self, spec, pixel_um: float) -> None:
        self._scale_bar = spec
        self._pixel_um = float(pixel_um or 0.0)
        self._redraw()

    def set_measures(self, items) -> None:
        self._measures = list(items)
        if self._selected_measure is not None and self._selected_measure >= len(self._measures):
            self._selected_measure = None
        self._redraw()

    def set_measure(self, start=None, end=None, label: str = '') -> None:
        if start is None:
            self._measures = []
        elif end is None:
            self._measures = [{'start': start, 'end': start, 'label': '', 'color': '#06d6a0'}]
        else:
            self._measures = [{'start': start, 'end': end, 'label': label, 'color': '#06d6a0'}]
        self._redraw()
    def image_shape(self) -> tuple[int, int]:
        return self._shape
    def set_image(self, array: np.ndarray, colormap: str = 'gray',
                  vmin: float | None = None, vmax: float | None = None) -> None:
        self._label.setStyleSheet('')
        data = np.asarray(array)
        if data.ndim == 3 and data.shape[2] == 3:
            rgb = np.clip(data, 0, 255).astype(np.uint8)
            self._show_bar = False
        elif data.ndim == 2:
            rgb = render_scalar(data, colormap, vmin, vmax)
            finite = data[np.isfinite(data)]
            if finite.size:
                self._vmin = float(finite.min()) if vmin is None else float(vmin)
                self._vmax = float(finite.max()) if vmax is None else float(vmax)
            self._colormap = colormap
            self._show_bar = True
        else:
            return
        height, width = rgb.shape[:2]
        self._shape = (height, width)
        rgb = np.ascontiguousarray(rgb)
        image = QImage(rgb.data, width, height, 3 * width,
                       QImage.Format.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(image)
        self._redraw()
    def _redraw(self) -> None:
        if self._pixmap is None:
            return
        label_size = self._label.contentsRect().size()
        if label_size.width() < 4 or label_size.height() < 4:
            return
        bar_width = 58 if self._show_bar else 0
        usable = label_size
        if bar_width:
            usable = QSize(max(4, label_size.width() - bar_width),
                           label_size.height())
        scaled = self._pixmap.scaled(usable,
                                     Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        self._scale = scaled.width() / max(1, self._pixmap.width())
        self._origin = QPointF((usable.width() - scaled.width()) / 2.0,
                               (usable.height() - scaled.height()) / 2.0)
        canvas = QPixmap(label_size)
        canvas.fill(QColor(plot_background()))
        painter = QPainter(canvas)
        painter.drawPixmap(int(self._origin.x()), int(self._origin.y()), scaled)
        sx = scaled.width() / max(1, self._shape[1])
        sy = scaled.height() / max(1, self._shape[0])
        def to_screen(row: float, col: float) -> QPointF:
            return QPointF(self._origin.x() + (col - 0.5) * sx,
                           self._origin.y() + (row - 0.5) * sy)
        if self._roi is not None:
            (r0, c0), (r1, c1) = self._roi
            top_left = to_screen(min(r0, r1), min(c0, c1))
            bottom_right = to_screen(max(r0, r1) + 1, max(c0, c1) + 1)
            pen = QPen(QColor('#ffd166'))
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(int(top_left.x()), int(top_left.y()),
                             int(bottom_right.x() - top_left.x()),
                             int(bottom_right.y() - top_left.y()))
        if self._pending_roi is not None:
            rect = self._roi_screen_rect()
            pen = QPen(QColor('#8be9fd'))
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(int(rect.left()), int(rect.top()),
                             int(rect.width()), int(rect.height()))
            painter.setPen(QPen(QColor('#8be9fd')))
            painter.setBrush(QColor('#8be9fd'))
            for hx, hy in self._roi_handle_points(rect):
                painter.drawRect(int(hx) - 3, int(hy) - 3, 6, 6)
            bounds = self.pending_roi_bounds()
            if bounds is not None:
                r0, c0, r1, c1 = bounds
                painter.setPen(QPen(QColor('#8be9fd')))
                text = f'{c1 - c0 + 1} x {r1 - r0 + 1}'
                ty = int(rect.top()) - 6
                if ty < 12:
                    ty = int(rect.bottom()) + 14
                painter.drawText(int(rect.left()) + 2, ty, text)
            painter.setBrush(Qt.BrushStyle.NoBrush)
        if self._pending_corner is not None:
            row, col = self._pending_corner
            centre = to_screen(row, col)
            pen = QPen(QColor('#8be9fd'))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawEllipse(int(centre.x() - 5), int(centre.y() - 5), 10, 10)
        if self._scan_line is not None:
            start, end = self._scan_line
            p0 = to_screen(start[0], start[1])
            p1 = to_screen(end[0], end[1])
            colour = QColor('#8be9fd')
            if start != end:
                self._draw_arrow(painter, p0, p1, colour)
            pen = QPen(colour)
            pen.setWidth(2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(int(p0.x() - 4), int(p0.y() - 4), 8, 8)
        def draw_measure(start, end, label, colour, label_offset=None,
                         index=None, alpha=255, rotation=0, selected=False):
            p0 = to_screen(start[0], start[1])
            p1 = to_screen(end[0], end[1])
            colour.setAlpha(alpha)
            if selected:
                halo = QPen(QColor(colour.red(), colour.green(), colour.blue(), 90))
                halo.setWidth(6)
                painter.setPen(halo)
                if start != end:
                    painter.drawLine(int(p0.x()), int(p0.y()), int(p1.x()), int(p1.y()))
                for point in {start, end}:
                    centre = to_screen(point[0], point[1])
                    painter.drawEllipse(int(centre.x() - 6), int(centre.y() - 6), 12, 12)
            pen = QPen(colour)
            pen.setWidth(2)
            painter.setPen(pen)
            if start != end:
                painter.drawLine(int(p0.x()), int(p0.y()), int(p1.x()), int(p1.y()))
            for point in {start, end}:
                centre = to_screen(point[0], point[1])
                painter.drawEllipse(int(centre.x() - 4), int(centre.y() - 4), 8, 8)
            if label and start != end:
                offset = label_offset or (2.0, -1.5)
                scale = max(0.05, abs(self._scale))
                mid = QPointF((p0.x() + p1.x()) / 2 + offset[0] * scale,
                              (p0.y() + p1.y()) / 2 + offset[1] * scale)
                metrics = painter.fontMetrics()
                text_w = metrics.horizontalAdvance(label)
                text_h = metrics.height()
                painter.save()
                painter.translate(mid)
                if rotation:
                    painter.rotate(rotation)
                if selected:
                    painter.setPen(QPen(colour))
                    painter.setBrush(QColor(colour.red(), colour.green(), colour.blue(), 60))
                    painter.drawRoundedRect(QRectF(-text_w / 2.0 - 3, -text_h / 2.0 - 2,
                                                   text_w + 6, text_h + 4), 3, 3)
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(colour))
                painter.drawText(QPointF(-text_w / 2.0, metrics.descent()), label)
                painter.restore()
                if index is not None:
                    self._label_hits.append((index, QPointF(mid.x(), mid.y()),
                                             text_w / 2.0, text_h, rotation))

        self._label_hits.clear()
        for index, item in enumerate(self._measures):
            draw_measure(item['start'], item['end'], item.get('label', ''),
                         QColor(item.get('color', '#06d6a0')),
                         item.get('label_offset'), index,
                         rotation=int(item.get('label_rotation', 0) or 0),
                         selected=(index == self._selected_measure))
        if self._drag_start is not None and self._drag_current is not None:
            if self._pick_mode == 'linescan':
                p0 = to_screen(self._drag_start[0], self._drag_start[1])
                p1 = to_screen(self._drag_current[0], self._drag_current[1])
                colour = QColor('#8be9fd')
                self._draw_arrow(painter, p0, p1, colour)
                painter.setPen(QPen(colour))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(int(p0.x() - 4), int(p0.y() - 4), 8, 8)
            else:
                draw_measure(self._drag_start, self._drag_current, 'dragging...',
                             QColor('#06d6a0'), alpha=160)
        if self._marker is not None:
            row, col = self._marker
            centre = to_screen(row, col)
            pen = QPen(QColor('#ff5c5c'))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawRect(int(centre.x() - sx / 2), int(centre.y() - sy / 2),
                             max(3, int(sx)), max(3, int(sy)))
        if self._show_bar and scaled.height() > 30:
            bar_x = int(self._origin.x() + scaled.width() + 12)
            bar_top = int(self._origin.y())
            bar_height = int(scaled.height())
            bar_w = 14
            gradient = self._bar_brush(bar_w, bar_height)
            painter.fillRect(bar_x, bar_top, bar_w, bar_height, gradient)
            pen = QPen(QColor('#3a4a5c'))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawRect(bar_x, bar_top, bar_w, bar_height)
            painter.setPen(QColor('#aab8c8'))
            painter.drawText(bar_x + bar_w + 4, bar_top + 9,
                             _short(self._vmax))
            painter.drawText(bar_x + bar_w + 4, bar_top + bar_height,
                             _short(self._vmin))
        self._draw_scale_bar(painter, scaled)
        painter.end()
        self._label.setPixmap(canvas)
    def _bar_brush(self, width: int, height: int):
        from matplotlib import colormaps as mpl_colormaps
        from PyQt6.QtGui import QLinearGradient
        key = 'viridis' if self._colormap == 'parula' else self._colormap
        try:
            cmap = mpl_colormaps[key]
        except KeyError:
            cmap = mpl_colormaps['gray']
        gradient = QLinearGradient(0, 0, 0, height)
        for step in range(11):
            t = step / 10.0
            r, g, b, _ = cmap(t)
            gradient.setColorAt(1.0 - t, QColor(int(r * 255), int(g * 255), int(b * 255)))
        return gradient
    def _image_point(self, event: QMouseEvent):
        if self._pixmap is None or self._scale <= 0:
            return None
        position = event.position()
        col = int((position.x() - self._origin.x()) / self._scale) + 1
        row = int((position.y() - self._origin.y()) / self._scale) + 1
        rows, cols = self._shape
        if not (1 <= row <= rows and 1 <= col <= cols):
            return None
        return row, col

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit()
        if self._pixmap is None or event.button() != Qt.MouseButton.LeftButton:
            return
        if self._pick_mode == 'measure':
            hit = self._label_at(event.position())
            if hit is not None:
                self.setFocus(Qt.FocusReason.MouseFocusReason)
                self._select_measure(hit)
                self._label_drag = {'index': hit,
                                    'origin': event.position(),
                                    'offset': self._measures[hit].get('label_offset') or (2.0, -1.5)}
                self._redraw()
                return
            line_hit = self._measure_hit_at(event.position())
            if line_hit is not None:
                self.setFocus(Qt.FocusReason.MouseFocusReason)
                self._select_measure(line_hit)
                item = self._measures[line_hit]
                self._measure_drag = {'index': line_hit, 'origin': event.position(),
                                      'start': item['start'], 'end': item['end']}
                self._redraw()
                return
            self._select_measure(None)
            point = self._image_point(event)
            if point is None:
                return
            self._drag_start = point
            self._drag_current = point
            self._redraw()
            return
        if self._pick_mode == 'linescan':
            point = self._image_point(event)
            if point is None:
                return
            self._drag_start = point
            self._drag_current = point
            self._redraw()
            return
        if self._pick_mode == 'roi':
            self._roi_mouse_press(event.position())
            return
        position = event.position()
        if self._scale <= 0:
            return
        col = int((position.x() - self._origin.x()) / self._scale) + 1
        row = int((position.y() - self._origin.y()) / self._scale) + 1
        rows, cols = self._shape
        if not (1 <= row <= rows and 1 <= col <= cols):
            return
        if self._pick_mode == 'off':
            return
        if self._pick_mode == 'measure':
            self.measurePicked.emit(row, col)
        else:
            self.pixelClicked.emit(row, col)
    def _draw_scale_bar(self, painter, scaled) -> None:
        spec = self._scale_bar
        if not spec or not spec.get('enabled'):
            return
        length_nm = float(spec.get('length_nm', 500))
        pixel = self._pixel_um
        if pixel <= 0 or length_nm <= 0:
            return
        image_width_um = self._shape[1] * pixel
        fraction = (length_nm / 1000.0) / image_width_um
        if fraction <= 0 or fraction >= 0.85:
            return
        margin = 0.06
        offset = spec.get('offset') or [0.0, 0.0]
        shift_x = float(offset[0]) if len(offset) > 0 else 0.0
        shift_y = float(offset[1]) if len(offset) > 1 else 0.0
        position = spec.get('position', 'br')
        y_frac = (1.0 - margin if position in ('tl', 'tr') else margin) + shift_y
        x_start = ((1.0 - margin - fraction)
                   if position in ('tr', 'br') else margin) + shift_x
        y_frac = max(0.02, min(0.96, y_frac))
        x_start = max(0.01, min(0.99 - fraction, x_start))
        y_frac = 1.0 - y_frac
        colour = spec.get('color') or '#ffffff'
        width = float(spec.get('line_width', 2.0))
        x0 = self._origin.x() + x_start * scaled.width()
        x1 = x0 + fraction * scaled.width()
        y = self._origin.y() + y_frac * scaled.height()
        pen = QPen(QColor(colour))
        pen.setWidthF(width)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(x0, y), QPointF(x1, y))
        font = painter.font()
        font.setPointSizeF(max(4.0, float(spec.get('font_size', 10)) * 0.75))
        painter.setFont(font)
        painter.setPen(QPen(QColor(colour)))
        metrics = painter.fontMetrics()
        label = f'{length_nm:g} nm'
        half = metrics.horizontalAdvance(label) / 2.0
        above = position in ('bl', 'br')
        gap = 4 + width
        base_y = y - gap if above else y + gap + metrics.ascent()
        painter.drawText(QPointF((x0 + x1) / 2 - half, base_y), label)

    def _label_at(self, position):
        for index, centre, half_w, height, rotation in self._label_hits:
            dx = position.x() - centre.x()
            dy = position.y() - centre.y()
            if rotation:
                angle = math.radians(-rotation)
                dx, dy = (dx * math.cos(angle) - dy * math.sin(angle),
                          dx * math.sin(angle) + dy * math.cos(angle))
            if abs(dx) <= half_w + 4 and abs(dy) <= max(height, 12) / 2.0 + 4:
                return index
        return None

    def _measure_hit_at(self, position):
        if self._scale <= 0:
            return None
        px, py = position.x(), position.y()
        for index in range(len(self._measures) - 1, -1, -1):
            item = self._measures[index]
            (r0, c0), (r1, c1) = item['start'], item['end']
            p0 = self._image_to_screen(c0 - 0.5, r0 - 0.5)
            p1 = self._image_to_screen(c1 - 0.5, r1 - 0.5)
            dx, dy = p1.x() - p0.x(), p1.y() - p0.y()
            length2 = dx * dx + dy * dy
            if length2 < 1e-6:
                t = 0.0
            else:
                t = max(0.0, min(1.0, ((px - p0.x()) * dx + (py - p0.y()) * dy) / length2))
            cx, cy = p0.x() + t * dx, p0.y() + t * dy
            if math.hypot(px - cx, py - cy) <= 6.0:
                return index
        return None

    def _select_measure(self, index) -> None:
        if self._selected_measure != index:
            self._selected_measure = index
            self.measureSelected.emit(-1 if index is None else index)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._roi_drag_mode is not None:
            point = self._screen_to_image(event.position())
            if point is not None:
                self._roi_apply_drag(point)
                self._redraw()
            return
        if self._pick_mode == 'roi' and self._pending_roi is not None:
            self._roi_hover_cursor(event.position())
        if self._label_drag is not None:
            delta = event.position() - self._label_drag['origin']
            base = self._label_drag['offset']
            scale = max(0.05, abs(self._scale))
            self._measures[self._label_drag['index']]['label_offset'] = (
                base[0] + delta.x() / scale, base[1] + delta.y() / scale)
            self._redraw()
            return
        if self._measure_drag is not None:
            delta = event.position() - self._measure_drag['origin']
            scale = max(0.05, abs(self._scale))
            d_col = int(round(delta.x() / scale))
            d_row = int(round(delta.y() / scale))
            start = self._measure_drag['start']
            end = self._measure_drag['end']
            rows, cols = self._shape
            d_row = max(1 - min(start[0], end[0]), min(rows - max(start[0], end[0]), d_row))
            d_col = max(1 - min(start[1], end[1]), min(cols - max(start[1], end[1]), d_col))
            item = self._measures[self._measure_drag['index']]
            item['start'] = (start[0] + d_row, start[1] + d_col)
            item['end'] = (end[0] + d_row, end[1] + d_col)
            self._redraw()
            return
        if self._drag_start is None:
            return
        point = self._image_point(event)
        if point is None:
            return
        self._drag_current = point
        self._redraw()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._roi_drag_mode is not None and event.button() == Qt.MouseButton.LeftButton:
            mode = self._roi_drag_mode
            self._roi_drag_mode = None
            self._roi_drag_origin = None
            self._roi_drag_rect = None
            rect = self._pending_roi
            if mode == 'new' and rect is not None:
                if (rect[2] - rect[0]) < 0.05 or (rect[3] - rect[1]) < 0.05:
                    self._pending_roi = self._roi_before_drag
            self._roi_before_drag = None
            self._redraw()
            return
        if self._label_drag is not None:
            index = self._label_drag['index']
            self._label_drag = None
            self._redraw()
            if 0 <= index < len(self._measures):
                offset = self._measures[index].get('label_offset') or (2.0, -1.5)
                self.measureLabelMoved.emit(index, float(offset[0]), float(offset[1]))
            return
        if self._measure_drag is not None and event.button() == Qt.MouseButton.LeftButton:
            index = self._measure_drag['index']
            self._measure_drag = None
            if 0 <= index < len(self._measures):
                item = self._measures[index]
                self.measureMoved.emit(index, int(item['start'][0]), int(item['start'][1]),
                                       int(item['end'][0]), int(item['end'][1]))
            self._redraw()
            return
        if self._drag_start is None or event.button() != Qt.MouseButton.LeftButton:
            return
        end = self._drag_current or self._drag_start
        start = self._drag_start
        self._drag_start = None
        self._drag_current = None
        if start != end:
            if self._pick_mode == 'linescan':
                self.lineScanCompleted.emit(start[0], start[1], end[0], end[1])
            else:
                self.measureCompleted.emit(start[0], start[1], end[0], end[1])
        self._redraw()

    def eventFilter(self, watched, event) -> bool:
        if watched is self._label and event.type() == QEvent.Type.Resize:
            self._redraw()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event) -> None:
        if self._pick_mode == 'roi':
            key = event.key()
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                bounds = self.pending_roi_bounds()
                if bounds is not None:
                    self.roiConfirmed.emit(*bounds)
                return
            if key == Qt.Key.Key_Escape:
                self.clear_pending_roi()
                self.roiCancelled.emit()
                return
        if self._selected_measure is not None:
            if (event.modifiers() & Qt.KeyboardModifier.ControlModifier
                    and event.key() == Qt.Key.Key_R):
                self.measureRotated.emit(self._selected_measure, 90)
                return
            if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
                self.measureDeleted.emit(self._selected_measure)
                return
        super().keyPressEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._redraw()

class PlotCanvas(FigureCanvasQTAgg):
    activated = pyqtSignal()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit()
        super().mousePressEvent(event)

    def __init__(self, parent=None, height: int = 240):
        self._figure = Figure(figsize=(5, 3), dpi=100, facecolor=plot_background())
        super().__init__(self._figure)
        self.setParent(parent)
        self.setMinimumHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    @property
    def axes(self):
        if self._figure.axes:
            return self._figure.axes[0]
        return self._figure.add_subplot(111)
    def redraw(self, keep_background: bool = False) -> None:
        if not keep_background:
            background = plot_background()
            self._figure.set_facecolor(background)
            for axes in self._figure.axes:
                axes.set_facecolor(background)
        self._figure.tight_layout()
        self.draw_idle()

class MetricLabel(QLabel):
    def __init__(self, text: str = '', parent=None):
        super().__init__(text, parent)
        self.setObjectName('statusHint')
        self.setWordWrap(True)

def colormap_preview(name: str, width: int = 72, height: int = 14) -> QPixmap:
    pixmap = QPixmap(width, height)
    painter = QPainter(pixmap)
    lut = _colormap_lut(name)
    for x in range(width):
        index = int(round(x * 255 / max(1, width - 1)))
        r, g, b = (int(v) for v in lut[index])
        painter.setPen(QColor(r, g, b))
        painter.drawLine(x, 0, x, height)
    painter.end()
    return pixmap


class RangeSlider(QWidget):
    """Two-handle slider over a histogram of the mapped values."""

    valuesChanged = pyqtSignal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._minimum = 0.0
        self._maximum = 1.0
        self._low = 0.0
        self._high = 1.0
        self._colormap = 'viridis'
        self._active = None
        self._drag_width = 0.0
        self._drag_offset = 0.0
        self._edges = None
        self._counts = None
        self._values_id = None
        self.setMinimumHeight(70)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Fixed)

    def set_colormap(self, name: str) -> None:
        if name and name != self._colormap:
            self._colormap = name
            self.update()

    def set_histogram(self, values) -> None:
        if values is None:
            self._edges = None
            self._counts = None
            self._values_id = None
            self.update()
            return
        if id(values) == self._values_id and self._edges is not None:
            return
        arr = np.asarray(values, dtype=float).ravel()
        finite = arr[np.isfinite(arr)]
        self._values_id = id(values)
        if finite.size == 0 or self._maximum <= self._minimum:
            self._edges = None
            self._counts = None
        else:
            counts, edges = np.histogram(finite, bins=64,
                                         range=(self._minimum, self._maximum))
            self._edges = edges
            self._counts = counts
        self.update()

    def setRange(self, minimum: float, maximum: float) -> None:
        if maximum <= minimum:
            maximum = minimum + 1.0
        changed = (float(minimum), float(maximum)) != (self._minimum, self._maximum)
        self._minimum = float(minimum)
        self._maximum = float(maximum)
        self._low = max(self._minimum, min(self._low, self._maximum))
        self._high = max(self._low, min(self._high, self._maximum))
        if changed:
            self._values_id = None
        self.update()

    def setValues(self, low: float, high: float) -> None:
        low = max(self._minimum, min(float(low), self._maximum))
        high = max(low, min(float(high), self._maximum))
        if (low, high) == (self._low, self._high):
            return
        self._low, self._high = low, high
        self.update()
        self.valuesChanged.emit(self._low, self._high)

    def values(self) -> tuple:
        return self._low, self._high

    def _track(self) -> QRectF:
        margin = 12.0
        return QRectF(margin, 4.0, max(1.0, self.width() - 2 * margin), 40.0)

    def _fraction(self, value: float) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return (value - self._minimum) / span

    def _value_at(self, x: float) -> float:
        track = self._track()
        if track.width() <= 0:
            return self._minimum
        fraction = (x - track.left()) / track.width()
        fraction = max(0.0, min(1.0, fraction))
        return self._minimum + fraction * (self._maximum - self._minimum)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = self._track()
        text_colour = self.palette().windowText().color()
        accent = QColor('#2e7dff')
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(plot_background()))
        painter.drawRoundedRect(track, 3.0, 3.0)
        low_x = track.left() + self._fraction(self._low) * track.width()
        high_x = track.left() + self._fraction(self._high) * track.width()
        counts = self._counts
        if counts is not None and counts.size and float(counts.max()) > 0:
            peak = float(counts.max())
            bars = counts.size
            bar_w = track.width() / bars
            inner = track.height() - 2.0
            for index in range(bars):
                value = float(counts[index])
                if value <= 0:
                    continue
                height = value / peak * inner
                x0 = track.left() + index * bar_w
                middle = x0 + 0.5 * bar_w
                fill = QColor(text_colour)
                fill.setAlpha(160 if low_x <= middle <= high_x else 55)
                painter.setBrush(fill)
                painter.drawRect(QRectF(x0, track.bottom() - height, bar_w + 0.5, height))
        painter.setPen(QPen(accent, 2.0))
        for x in (low_x, high_x):
            painter.drawLine(QPointF(x, track.top() - 2.0),
                             QPointF(x, track.bottom() + 2.0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        for x in (low_x, high_x):
            painter.drawRoundedRect(QRectF(x - 4.0, track.bottom() - 4.0, 8.0, 8.0), 2.0, 2.0)
        painter.setPen(text_colour)
        metrics = painter.fontMetrics()
        left_text = f'Low {self._low:.4g}'
        right_text = f'High {self._high:.4g}'
        y = track.bottom() + 16.0
        painter.drawText(QPointF(track.left(), y), left_text)
        painter.drawText(QPointF(track.right() - metrics.horizontalAdvance(right_text), y), right_text)

    def _nearest(self, x: float) -> str:
        track = self._track()
        low_x = track.left() + self._fraction(self._low) * track.width()
        high_x = track.left() + self._fraction(self._high) * track.width()
        return 'low' if abs(x - low_x) <= abs(x - high_x) else 'high'

    def _handle_x(self) -> tuple:
        track = self._track()
        return (track.left() + self._fraction(self._low) * track.width(),
                track.left() + self._fraction(self._high) * track.width())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()
        low_x, high_x = self._handle_x()
        if low_x < x < high_x:
            self._active = 'pan'
            self._drag_width = self._high - self._low
            self._drag_offset = self._value_at(x) - self._low
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self._active = self._nearest(x)
            self._apply(x)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._active is not None:
            self._apply(event.position().x())
            return
        low_x, high_x = self._handle_x()
        if low_x < event.position().x() < high_x:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._active = None
        self.unsetCursor()

    def _apply(self, x: float) -> None:
        value = self._value_at(x)
        if self._active == 'low':
            self.setValues(min(value, self._high), self._high)
        elif self._active == 'high':
            self.setValues(self._low, max(value, self._low))
        elif self._active == 'pan':
            width = self._drag_width
            low = value - self._drag_offset
            low = max(self._minimum, min(low, self._maximum - width))
            self.setValues(low, low + width)

class BandSlider(QWidget):
    """Two-handle wavelength band selector drawn over a spectrum preview."""

    valuesChanged = pyqtSignal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._minimum = 200.0
        self._maximum = 800.0
        self._low = 200.0
        self._high = 800.0
        self._xs = None
        self._ys = None
        self._active = None
        self._drag_width = 0.0
        self._drag_offset = 0.0
        self.setMinimumHeight(92)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Fixed)

    def set_spectrum(self, xs, ys) -> None:
        self._xs = None if xs is None else np.asarray(xs, dtype=float)
        self._ys = None if ys is None else np.asarray(ys, dtype=float)
        self.update()

    def setRange(self, minimum: float, maximum: float) -> None:
        if maximum <= minimum:
            maximum = minimum + 1.0
        self._minimum = float(minimum)
        self._maximum = float(maximum)
        self._low = max(self._minimum, min(self._low, self._maximum))
        self._high = max(self._low, min(self._high, self._maximum))
        self.update()

    def setValues(self, low: float, high: float) -> None:
        low = max(self._minimum, min(float(low), self._maximum))
        high = max(low, min(float(high), self._maximum))
        if (low, high) == (self._low, self._high):
            return
        self._low, self._high = low, high
        self.update()
        self.valuesChanged.emit(self._low, self._high)

    def values(self) -> tuple:
        return self._low, self._high

    def _plot_rect(self) -> QRectF:
        margin = 12.0
        return QRectF(margin, 20.0, max(1.0, self.width() - 2 * margin), 40.0)

    def _fraction(self, value: float) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return (value - self._minimum) / span

    def _value_at(self, x: float) -> float:
        plot = self._plot_rect()
        fraction = (x - plot.left()) / max(1.0, plot.width())
        fraction = max(0.0, min(1.0, fraction))
        value = self._minimum + fraction * (self._maximum - self._minimum)
        return round(value, 1)

    def _xs_px(self, plot: QRectF) -> tuple:
        low_x = plot.left() + self._fraction(self._low) * plot.width()
        high_x = plot.left() + self._fraction(self._high) * plot.width()
        return low_x, high_x

    def _curve_points(self, plot: QRectF) -> list:
        if self._ys is None or self._xs is None or self._ys.size < 2:
            return []
        ys = self._ys.astype(float)
        finite = np.isfinite(ys)
        if not finite.any():
            return []
        lo = float(ys[finite].min())
        hi = float(ys[finite].max())
        norm = np.zeros_like(ys)
        if hi > lo:
            norm[finite] = (ys[finite] - lo) / (hi - lo)
        span = max(1e-12, self._maximum - self._minimum)
        fx = (self._xs - self._minimum) / span
        keep = (fx >= 0.0) & (fx <= 1.0) & finite
        inner = max(1.0, plot.height() - 2.0)
        return [QPointF(plot.left() + float(f) * plot.width(),
                        plot.bottom() - 1.0 - float(v) * inner)
                for f, v in zip(fx[keep], norm[keep])]

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        plot = self._plot_rect()
        text_colour = self.palette().windowText().color()
        muted = QColor(text_colour)
        muted.setAlpha(150)
        accent = QColor('#2e7dff')
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(plot_background()))
        painter.drawRoundedRect(plot, 3.0, 3.0)
        points = self._curve_points(plot)
        low_x, high_x = self._xs_px(plot)
        if points:
            painter.setPen(QPen(muted, 1.0))
            painter.drawPolyline(QPolygonF(points))
            clip = QRectF(low_x, plot.top() - 1.0, max(0.0, high_x - low_x), plot.height() + 2.0)
            painter.save()
            painter.setClipRect(clip)
            painter.setPen(Qt.PenStyle.NoPen)
            fill = QColor(text_colour)
            fill.setAlpha(70)
            painter.setBrush(fill)
            polygon = QPolygonF(points + [QPointF(points[-1].x(), plot.bottom() - 1.0),
                                          QPointF(points[0].x(), plot.bottom() - 1.0)])
            painter.drawPolygon(polygon)
            painter.setPen(QPen(text_colour, 1.2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolyline(QPolygonF(points))
            painter.restore()
        painter.setPen(QPen(accent, 2.0))
        for x in (low_x, high_x):
            painter.drawLine(QPointF(x, plot.top() - 2.0), QPointF(x, plot.bottom() + 2.0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        for x in (low_x, high_x):
            painter.drawRoundedRect(QRectF(x - 4.0, plot.bottom() - 4.0, 8.0, 8.0), 2.0, 2.0)
        metrics = painter.fontMetrics()
        painter.setPen(text_colour)
        left_text = f'Low {self._low:.0f}'
        right_text = f'High {self._high:.0f}'
        painter.drawText(QPointF(plot.left(), 14.0), left_text)
        painter.drawText(QPointF(plot.right() - metrics.horizontalAdvance(right_text), 14.0), right_text)
        center = 0.5 * (self._low + self._high)
        width_text = f'Bandwidth {self._high - self._low:.1f} nm'
        center_text = f'Center {center:.0f} nm'
        bottom = plot.bottom() + 16.0
        painter.drawText(QPointF(plot.left(), bottom), center_text)
        painter.drawText(QPointF(plot.right() - metrics.horizontalAdvance(width_text), bottom), width_text)

    def _nearest(self, x: float) -> str:
        plot = self._plot_rect()
        low_x, high_x = self._xs_px(plot)
        return 'low' if abs(x - low_x) <= abs(x - high_x) else 'high'

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        plot = self._plot_rect()
        y = event.position().y()
        if not (plot.top() - 8.0 <= y <= plot.bottom() + 12.0):
            return
        x = event.position().x()
        low_x, high_x = self._xs_px(plot)
        if low_x < x < high_x:
            self._active = 'pan'
            self._drag_width = self._high - self._low
            self._drag_offset = self._value_at(x) - self._low
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self._active = self._nearest(x)
            self._apply(x)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._active is not None:
            self._apply(event.position().x())
            return
        low_x, high_x = self._xs_px(self._plot_rect())
        if low_x < event.position().x() < high_x:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._active = None
        self.unsetCursor()

    def _apply(self, x: float) -> None:
        value = self._value_at(x)
        gap = max(0.1, (self._maximum - self._minimum) * 0.002)
        if self._active == 'low':
            self.setValues(min(value, self._high - gap), self._high)
        elif self._active == 'high':
            self.setValues(self._low, max(value, self._low + gap))
        elif self._active == 'pan':
            width = self._drag_width
            low = round(value - self._drag_offset, 1)
            low = max(self._minimum, min(low, self._maximum - width))
            self.setValues(low, low + width)

def colormap_combo_entries(combo, options) -> None:
    combo.setIconSize(QSize(72, 14))
    for key, label in options:
        combo.addItem(QIcon(colormap_preview(key)), label, key)

