from __future__ import annotations


class LabelDragger:
    """Move the annotated labels with the mouse."""

    def __init__(self, canvas, axes, on_move=None):
        self.canvas = canvas
        self.axes = axes
        self._on_move = on_move
        self._active = None
        self._origin = None
        self._pointer = None
        canvas.mpl_connect('motion_notify_event', self._motion)
        canvas.mpl_connect('button_release_event', self._release)

    def _labels(self) -> list:
        return [text for text in self.axes.texts
                if text.get_visible() and text.get_text().strip()
                and getattr(text, 'xy', None) is not None]

    def _hit(self, event):
        renderer = self.canvas.get_renderer()
        found = None
        smallest = None
        for text in self._labels():
            box = text.get_window_extent(renderer).expanded(1.15, 1.15)
            if box.contains(event.x, event.y):
                area = box.width * box.height
                if found is None or area < smallest:
                    found, smallest = text, area
        return found

    def press(self, event) -> bool:
        if event is None or getattr(event, 'button', 1) != 1:
            return False
        if event.inaxes is not self.axes or event.xdata is None or event.ydata is None:
            return False
        text = self._hit(event)
        if text is None:
            return False
        self._active = text
        self._origin = (float(text.xy[0]), float(text.xy[1]))
        self._pointer = (float(event.xdata), float(event.ydata))
        return True

    def _motion(self, event) -> None:
        if self._active is None or event.inaxes is not self.axes:
            return
        if event.xdata is None or event.ydata is None:
            return
        dx = float(event.xdata) - self._pointer[0]
        dy = float(event.ydata) - self._pointer[1]
        position = (self._origin[0] + dx, self._origin[1] + dy)
        self._active.xy = position
        self._active.xyann = position
        self.canvas.draw_idle()
        if self._on_move is not None:
            self._on_move(self._active)

    def _release(self, _event) -> None:
        self._active = None
        self._origin = None
        self._pointer = None

    @property
    def active(self):
        return self._active

    @property
    def dragging(self) -> bool:
        return self._active is not None

    def reset(self) -> None:
        for text in self._labels():
            home = getattr(text, '_home_xy', None)
            if home is not None:
                text.xy = (float(home[0]), float(home[1]))
                text.xyann = (float(home[0]), float(home[1]))
        self.canvas.draw_idle()
