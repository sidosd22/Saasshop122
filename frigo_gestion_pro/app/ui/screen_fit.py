"""
Keep windows usable on small or scaled screens.

Several views declare minimum sizes designed for 1080p. On a 1366x768 laptop
with Windows display scaling, those minimums exceed the visible area: the
bottom buttons fall off-screen and the window shows an empty dark area. This
helper clamps the minimum and the initial size to the available screen.
"""
from PySide6.QtGui import QGuiApplication

_MARGIN = 0.92


def fit_to_screen(widget, width: int, height: int, min_width: int, min_height: int) -> None:
    """Apply a size that fits the screen the widget will be shown on."""
    screen = QGuiApplication.primaryScreen()
    if screen is None:
        widget.resize(width, height)
        widget.setMinimumSize(min_width, min_height)
        return
    avail = screen.availableGeometry()
    max_w = int(avail.width() * _MARGIN)
    max_h = int(avail.height() * _MARGIN)
    widget.setMinimumSize(min(min_width, max_w), min(min_height, max_h))
    widget.resize(min(width, max_w), min(height, max_h))
