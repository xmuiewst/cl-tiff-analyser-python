
import shutil
import json
import os
from pathlib import Path

THEME_SETTINGS = 'theme'
THEME_FOLLOW = 'system'

PALETTES = {
    'dark': {
        'window_bg': '#0f141b',
        'panel': '#151c25',
        'panel_alt': '#202a36',
        'panel_hover': '#293647',
        'panel_press': '#18212c',
        'border': '#273241',
        'border_strong': '#344253',
        'fg': '#dce5ee',
        'fg_strong': '#f0f5fa',
        'fg_muted': '#8190a0',
        'fg_hint': '#9fb4ca',
        'input_bg': '#121922',
        'deep_bg': '#0b1016',
        'status_bg': '#111821',
        'handle': '#1b2430',
        'accent': '#2e7dff',
        'accent_light': '#4c8dff',
        'danger': '#7f2e38',
        'danger_border': '#a44450',
        'disabled_fg': '#687483',
        'disabled_bg': '#171d25',
        'disabled_border': '#252e39',
        'plot_bg': '#121922',
        'plot_grid': '#273241',
        'plot_raw': '#8c98a6',
        'legend_bg': '#151c25',
    },
    'light': {
        'window_bg': '#f2f5f9',
        'panel': '#ffffff',
        'panel_alt': '#e8eef6',
        'panel_hover': '#dde6f1',
        'panel_press': '#d0dbe9',
        'border': '#d2dce7',
        'border_strong': '#b5c3d3',
        'fg': '#1f2a37',
        'fg_strong': '#0d1620',
        'fg_muted': '#5f6f7f',
        'fg_hint': '#48596b',
        'input_bg': '#ffffff',
        'deep_bg': '#fbfcfd',
        'status_bg': '#e9eff6',
        'handle': '#cfd9e5',
        'accent': '#1a6ee0',
        'accent_light': '#2e7dff',
        'danger': '#b8323f',
        'danger_border': '#d14a56',
        'disabled_fg': '#9aa6b2',
        'disabled_bg': '#eef1f5',
        'disabled_border': '#dde3ea',
        'plot_bg': '#ffffff',
        'plot_grid': '#d8e0e8',
        'plot_raw': '#7d8a97',
        'legend_bg': '#ffffff',
    },
}

CURRENT = 'dark'

STYLE_TEMPLATE = r"""
QMainWindow, QWidget {
    background: @window_bg;
    color: @fg;
    font-family: "Segoe UI", "Microsoft YaHei UI", "Noto Sans", sans-serif;
    font-size: 10pt;
}
QToolBar {
    background: @panel;
    border: 0;
    border-bottom: 1px solid @border;
    spacing: 8px;
    padding: 7px;
}
QToolButton, QPushButton {
    background: @panel_alt;
    border: 1px solid @border_strong;
    border-radius: 6px;
    padding: 6px 10px;
    color: @fg_strong;
}
QToolButton:hover, QPushButton:hover { background: @panel_hover; }
QToolButton:pressed, QPushButton:pressed { background: @panel_press; }
QPushButton#primaryButton {
    background: @accent;
    border-color: @accent;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#dangerButton {
    background: @danger;
    border-color: @danger_border;
    color: #ffffff;
}
QPushButton:disabled { color: @disabled_fg; background: @disabled_bg; border-color: @disabled_border; }
QGroupBox {
    border: 1px solid @border;
    border-radius: 8px;
    margin-top: 11px;
    padding: 12px 9px 9px 9px;
    font-weight: 600;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; color: @fg_hint; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background: @input_bg;
    border: 1px solid @border_strong;
    border-radius: 5px;
    padding: 4px 6px;
    color: @fg;
    selection-background-color: @accent;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: @accent_light; }
QComboBox QAbstractItemView {
    background: @input_bg;
    border: 1px solid @border_strong;
    color: @fg;
    selection-background-color: @accent;
    selection-color: #ffffff;
}
QTabWidget::pane { border: 1px solid @border; border-radius: 7px; top: -1px; }
QTabBar::tab { background: @panel; padding: 8px 15px; border: 1px solid @border; color: @fg_muted; }
QTabBar::tab:selected { background: @panel_alt; color: @fg_strong; border-bottom: 2px solid @accent_light; }
QProgressBar { border: 1px solid @border_strong; border-radius: 5px; text-align: center; background: @input_bg; color: @fg; }
QProgressBar::chunk { background: @accent; border-radius: 4px; }
QPlainTextEdit, QTextEdit, QTextBrowser { background: @deep_bg; border: 1px solid @border; border-radius: 6px; color: @fg; font-family: Consolas, monospace; }
QStatusBar { background: @status_bg; border-top: 1px solid @border; color: @fg_muted; }
QSplitter::handle { background: @handle; }
QScrollArea { border: 0; }
QSlider::groove:horizontal { height: 4px; background: @border; border-radius: 2px; }
QSlider::handle:horizontal { background: @accent; width: 14px; margin: -6px 0; border-radius: 7px; }
QSlider::sub-page:horizontal { background: @accent; border-radius: 2px; }
QLabel#muted { color: @fg_muted; }
QLabel#sectionTitle { font-size: 12pt; font-weight: 700; color: @fg_strong; }
QLabel#bigMetric { font-size: 14pt; font-weight: 700; color: @fg_strong; }
QLabel#statusHint { color: @fg_hint; }
QFrame#card { background: @panel; border: 1px solid @border; border-radius: 8px; }
QCheckBox { spacing: 6px; }
QCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; border: 1px solid @border_strong; background: @input_bg; }
QCheckBox::indicator:checked { background: @accent; border-color: @accent; }
MapPanel, SpectrumPanel {
    border: 1px solid @border;
    border-radius: 8px;
    background: @panel;
}
MapPanel[selected="true"], SpectrumPanel[selected="true"] {
    border: 2px solid @accent_light;
    background: @panel_alt;
}
QMenu { background: @panel; border: 1px solid @border; color: @fg; }
QMenu::item:selected { background: @accent; color: #ffffff; }
QDialog { background: @window_bg; }
"""


def _settings_path() -> Path:
    base = os.environ.get('APPDATA') or str(Path.home())
    current = Path(base) / 'CL-Analyser' / 'settings.json'
    legacy = Path(base) / 'ODEMIS-Analyser' / 'settings.json'
    if not current.exists() and legacy.exists():
        try:
            current.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(legacy, current)
        except Exception:
            pass
    return current


def load_settings() -> dict:
    try:
        return json.loads(_settings_path().read_text(encoding='utf-8'))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    path = _settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding='utf-8')
    except Exception:
        pass


def system_scheme() -> str:
    """Qt reports it on Windows; the registry covers styles that do not."""
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None:
            scheme = app.styleHints().colorScheme()
            if scheme == Qt.ColorScheme.Light:
                return 'light'
            if scheme == Qt.ColorScheme.Dark:
                return 'dark'
    except Exception:
        pass
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize')
        value, _ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
        winreg.CloseKey(key)
        return 'light' if value else 'dark'
    except Exception:
        return 'dark'


def resolve(name: str) -> str:
    if name in PALETTES:
        return name
    return system_scheme()


def palette(name: str | None = None) -> dict:
    return PALETTES[resolve(name or CURRENT)]


def build_stylesheet(name: str | None = None) -> str:
    css = STYLE_TEMPLATE
    values = palette(name)
    for key in sorted(values, key=len, reverse=True):
        css = css.replace('@' + key, values[key])
    return css


def apply_plot_style(name: str | None = None) -> None:
    import matplotlib
    p = palette(name)
    matplotlib.rcParams.update({
        'figure.facecolor': p['plot_bg'],
        'axes.facecolor': p['plot_bg'],
        'savefig.facecolor': p['plot_bg'],
        'axes.edgecolor': p['plot_grid'],
        'axes.labelcolor': p['fg'],
        'axes.titlecolor': p['fg'],
        'xtick.color': p['fg'],
        'ytick.color': p['fg'],
        'text.color': p['fg'],
        'grid.color': p['plot_grid'],
        'legend.facecolor': p['legend_bg'],
        'legend.edgecolor': p['plot_grid'],
        'axes.grid': True,
        'grid.alpha': 0.45,
    })


def set_theme(name: str) -> str:
    global CURRENT
    CURRENT = name
    settings = load_settings()
    settings[THEME_SETTINGS] = name
    save_settings(settings)
    apply_plot_style(name)
    return resolve(name)


def saved_theme() -> str:
    value = load_settings().get(THEME_SETTINGS)
    return value if value in ('dark', 'light', THEME_FOLLOW) else 'dark'


def plot_background() -> str:
    return palette()['plot_bg']


def plot_accent() -> str:
    return palette()['accent_light']


def plot_raw() -> str:
    return palette()['plot_raw']


def plot_grid() -> str:
    return palette()['plot_grid']


def plot_foreground() -> str:
    return palette()['fg']


APP_STYLESHEET = build_stylesheet('dark')
PLOT_BACKGROUND = PALETTES['dark']['plot_bg']
PLOT_FOREGROUND = PALETTES['dark']['fg']
PLOT_GRID = PALETTES['dark']['plot_grid']
PLOT_ACCENT = PALETTES['dark']['accent_light']
PLOT_RAW = PALETTES['dark']['plot_raw']


def apply_dark_plot_style() -> None:
    apply_plot_style('dark')
