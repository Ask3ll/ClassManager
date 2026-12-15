from functools import lru_cache

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer


_PERSON = (
    '<circle cx="6" cy="4.5" r="3.5"/>'
    '<path d="M0 15v-1a6 5 0 0 1 11-2l-3 3Z"/>'
)

_SYMBOLS = {
    "settings": (
        '<path d="M1 3h14v2H1zM1 11h14v2H1z"/>'
        '<circle cx="5" cy="4" r="3"/><circle cx="11" cy="12" r="3"/>'
        '<circle fill="white" cx="5" cy="4" r="1"/><circle fill="white" cx="11" cy="12" r="1"/>'
    ),
    "roster": (
        '<rect x="1" y="1" width="14" height="14" rx="1.5"/>'
        '<path fill="#6193ae" d="M3 1h2v14H3z"/>'
        '<path fill="white" d="M7 4h6v1.5H7zM7 7h6v1.5H7zM7 10h4v1.5H7z"/>'
    ),
    "edit": _PERSON + (
        '<path fill="#226b80" stroke="white" stroke-width=".8" '
        'd="M7 16l.5-3.5 6-6 2.5 2.5-6 6.5zM12 8l2.5 2.5"/>'
    ),
    "choose": (
        '<circle cx="8" cy="8" r="7.5" fill="#226b80"/>'
        '<path fill="none" stroke="white" stroke-width="2" d="M4 8l3 3 5-6"/>'
    ),
    "sort": (
        '<path d="M4 1l4 5H5v9H3V6H0z"/>'
        '<path fill="#347892" d="M12 15l4-5h-3V1h-2v9H8z"/>'
    ),
    "seating": (
        '<path fill="#347892" d="M3 1h10v2H3z"/>'
        '<path d="M1 5h6v4H1zM9 5h6v4H9zM1 11h6v4H1zM9 11h6v4H9z"/>'
    ),
    "print": (
        '<path d="M3 1h10v3H3zM0 5h16v7h-3v3H3v-3H0z"/>'
        '<path fill="white" d="M5 10h6v3H5zM12 6h2v2h-2z"/>'
    ),
}


@lru_cache(maxsize=None)
def window_icon(name):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" '
           f'fill="#1e3e5a">{_SYMBOLS[name]}</svg>')
    renderer = QSvgRenderer(svg.encode())
    icon = QIcon()
    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        image = QPixmap(size, size)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        renderer.render(painter)
        painter.end()
        icon.addPixmap(image)
    return icon


def dialog_icon(dialog, name):
    dialog.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
    dialog.setWindowFlag(Qt.WindowMinimizeButtonHint, True)
    dialog.setWindowIcon(window_icon(name))
