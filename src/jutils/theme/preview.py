"""Drawings of a small app in a theme's colors."""

from dataclasses import asdict
from importlib.resources import files
from string import Template
from typing import override

from PySide6.QtCore import QPointF, QRectF, QSize, QSizeF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QSizePolicy, QWidget

from .model import DEFAULT_CORNERS, Corners, ThemeColors

SKETCH_SIZE = QSize(190, 116)  # as in sketch.svg

# The preview in the editor, sizes in px
_PREVIEW_SCALE = 1.6
_GAP = 8
_PADDING = 8
_SELECTED_TEXT = "Text on a selected row"


def paint_sketch(
    painter: QPainter, rect: QRectF, colors: ThemeColors, corners: Corners = DEFAULT_CORNERS
) -> None:
    """Draw the small app window of ``sketch.svg``.

    Args:
        painter: The active painter. Its state is restored afterwards.
        rect: Where to draw. It should have the shape of ``SKETCH_SIZE``.
        colors: The colors to draw with.
        corners: How round the corners of the window are.
    """
    template = files(__package__).joinpath("sketch.svg").read_text(encoding="utf-8")
    svg = Template(template).substitute(asdict(colors))
    window = QPainterPath()
    window.addRoundedRect(rect, corners.radius(8), corners.radius(8))
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setClipPath(window)
    QSvgRenderer(svg.encode()).render(painter, rect)
    painter.restore()


def paint_check(painter: QPainter, center: QPointF, colors: ThemeColors) -> None:
    """Draw the round mark of the theme in use.

    Args:
        painter: The active painter. Its state is restored afterwards.
        center: The middle of the mark.
        colors: The colors to draw with.
    """
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(colors.background), 2))
    painter.setBrush(QColor(colors.accent))
    painter.drawEllipse(center, 11, 11)
    pen = QPen(QColor(colors.on_accent), 2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(
        [center + QPointF(-4.5, 0.5), center + QPointF(-1.5, 3.5), center + QPointF(4.5, -3.5)]
    )
    painter.restore()


class ThemePreview(QWidget):
    """A sketch with real text below it, to judge a theme while it is edited."""

    def __init__(self, colors: ThemeColors, parent: QWidget | None = None) -> None:
        """Create the preview.

        Args:
            colors: The colors to show first.
            parent: The parent widget.
        """
        super().__init__(parent)
        self._colors = colors
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAccessibleName("Preview")

    def set_colors(self, colors: ThemeColors) -> None:
        """Show other colors.

        Args:
            colors: The colors to show.
        """
        self._colors = colors
        self.update()

    @override
    def sizeHint(self) -> QSize:
        sketch = SKETCH_SIZE * _PREVIEW_SCALE
        return QSize(sketch.width(), sketch.height() + _GAP + self._texts_height())

    @override
    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        texts_height = self._texts_height()
        size = QSizeF(SKETCH_SIZE).scaled(
            self.width() - 1,  # room for the outline
            self.height() - _GAP - texts_height - 1,
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        sketch = QRectF(QPointF((self.width() - size.width()) / 2, 0.5), size)
        texts = QRectF(sketch.left(), sketch.bottom() + _GAP, size.width(), texts_height - 1)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            paint_sketch(painter, sketch, self._colors)
            self._paint_box(painter, sketch, None)
            self._paint_box(painter, texts, self._colors.surface)
            self._paint_texts(painter, texts.adjusted(_PADDING, _PADDING, -_PADDING, -_PADDING))

    def _row_height(self) -> int:
        return self.fontMetrics().height() + _PADDING

    def _texts_height(self) -> int:
        return len(self._texts()) * self._row_height() + 2 * _PADDING

    def _texts(self) -> tuple[tuple[str, str], ...]:
        colors = self._colors
        return (
            ("Normal text", colors.text),
            ("Secondary text", colors.muted),
            ("Disabled text", colors.disabled),
            (_SELECTED_TEXT, colors.text),
            ("A link", colors.accent_text),
        )

    def _paint_box(self, painter: QPainter, rect: QRectF, fill: str | None) -> None:
        painter.setPen(QColor(self._colors.border))
        painter.setBrush(QColor(fill) if fill else Qt.BrushStyle.NoBrush)
        radius = DEFAULT_CORNERS.radius(8)
        painter.drawRoundedRect(rect, radius, radius)

    def _paint_texts(self, painter: QPainter, rect: QRectF) -> None:
        row = QRectF(rect.topLeft(), QSizeF(rect.width(), self._row_height()))
        for text, color in self._texts():
            if text == _SELECTED_TEXT:
                painter.fillRect(row, QColor(self._colors.selection))
            painter.setPen(QColor(color))
            inside = row.adjusted(_PADDING, 0, -_PADDING, 0)
            painter.drawText(inside, Qt.AlignmentFlag.AlignVCenter, text)
            row.translate(0, row.height())
