import sys

from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import (
    QAction,
    QColor,
    QGuiApplication,
    QIcon,
    QImage,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QColorDialog,
    QGraphicsScene,
    QGraphicsView,
    QMainWindow,
    QToolBar,
)


class SketchBoard(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._canvas_size = QPoint(2400, 1800)
        self._bg_color = QColor("white")
        self._image = QImage(
            self._canvas_size.x(),
            self._canvas_size.y(),
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        self._image.fill(self._bg_color)

        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._pixmap_item = self._scene.addPixmap(QPixmap.fromImage(self._image))
        self._scene.setSceneRect(0, 0, self._canvas_size.x(), self._canvas_size.y())

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self._pen_color = QColor("black")
        self._last_color = QColor(self._pen_color)
        self._eraser_on = False
        self._pen_width = 3
        self._drawing = False
        self._panning = False
        self._last_scene_pos = QPointF()
        self._last_pan_pos = QPoint()
        self._zoom_level = 1.0

    def set_color(self, color: QColor) -> None:
        self._pen_color = color
        if not self._eraser_on:
            self._last_color = QColor(color)

    def set_eraser(self, enabled: bool) -> None:
        if enabled and not self._eraser_on:
            self._last_color = QColor(self._pen_color)
            self._pen_color = QColor(self._bg_color)
        elif not enabled and self._eraser_on:
            self._pen_color = QColor(self._last_color)
        self._eraser_on = enabled

    def set_pen_width(self, width: int) -> None:
        self._pen_width = max(1, width)

    def canvas_image(self) -> QImage:
        return self._image

    def current_color(self) -> QColor:
        return self._pen_color

    def clear_canvas(self) -> None:
        self._image.fill(self._bg_color)
        self._pixmap_item.setPixmap(QPixmap.fromImage(self._image))

    def _draw_to(self, scene_pos: QPointF) -> None:
        painter = QPainter(self._image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(
            self._pen_color,
            self._pen_width,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        painter.drawLine(self._last_scene_pos, scene_pos)
        painter.end()
        self._pixmap_item.setPixmap(QPixmap.fromImage(self._image))

    def wheelEvent(self, event) -> None:
        if event.angleDelta().y() == 0:
            return
        factor = 1.25 if event.angleDelta().y() > 0 else 0.8
        new_zoom = self._zoom_level * factor
        if 0.1 <= new_zoom <= 10.0:
            self._zoom_level = new_zoom
            self.scale(factor, factor)
        event.accept()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drawing = True
            self._last_scene_pos = self.mapToScene(event.position().toPoint())
            event.accept()
            return
        if event.button() in (Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self._panning = True
            self._last_pan_pos = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drawing:
            scene_pos = self.mapToScene(event.position().toPoint())
            self._draw_to(scene_pos)
            self._last_scene_pos = scene_pos
            event.accept()
            return
        if self._panning:
            delta = event.position().toPoint() - self._last_pan_pos
            self._last_pan_pos = event.position().toPoint()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drawing:
            self._drawing = False
            event.accept()
            return
        if event.button() in (Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self._panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Sketch Board")

        self._board = SketchBoard(self)
        self.setCentralWidget(self._board)

        self._toolbar = QToolBar("Tools", self)
        self.addToolBar(self._toolbar)
        self._add_color_actions()
        self._add_width_actions()
        self._add_eraser_clear_actions()

    def _add_color_actions(self) -> None:
        colors = [
            ("Black", QColor("#111111")),
            ("Red", QColor("#c0392b")),
            ("Green", QColor("#1e8449")),
            ("Blue", QColor("#1f618d")),
            ("Orange", QColor("#d35400")),
            ("Brown", QColor("#6e2c00")),
        ]
        for name, color in colors:
            action = QAction(name, self)
            swatch = QPixmap(14, 14)
            swatch.fill(color)
            action.setIcon(QIcon(swatch))
            action.triggered.connect(
                lambda checked=False, c=color: self._set_draw_color(c)
            )
            self._toolbar.addAction(action)

        self._toolbar.addSeparator()
        custom_action = QAction("Color...", self)
        custom_action.triggered.connect(self._pick_color)
        self._toolbar.addAction(custom_action)

    def _add_width_actions(self) -> None:
        self._toolbar.addSeparator()
        for width in (2, 4, 8, 12):
            action = QAction(f"{width}px", self)
            action.triggered.connect(
                lambda checked=False, w=width: self._board.set_pen_width(w)
            )
            self._toolbar.addAction(action)

    def _add_eraser_clear_actions(self) -> None:
        self._toolbar.addSeparator()
        self._eraser_action = QAction("Eraser", self)
        self._eraser_action.setCheckable(True)
        self._eraser_action.toggled.connect(self._board.set_eraser)
        self._toolbar.addAction(self._eraser_action)

        clear_action = QAction("Clear", self)
        clear_action.triggered.connect(self._board.clear_canvas)
        self._toolbar.addAction(clear_action)

    def _set_draw_color(self, color: QColor) -> None:
        if self._eraser_action.isChecked():
            self._eraser_action.setChecked(False)
        self._board.set_color(color)

    def _pick_color(self) -> None:
        color = QColorDialog.getColor(self._board.current_color(), self)
        if color.isValid():
            self._set_draw_color(color)

    def _copy_board_to_clipboard(self) -> None:
        image = self._board.canvas_image().copy()
        QGuiApplication.clipboard().setImage(image)

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.WindowDeactivate:
            self._copy_board_to_clipboard()
        return super().event(event)


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.resize(1100, 800)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
