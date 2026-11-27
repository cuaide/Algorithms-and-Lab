
from PySide6 import QtCore, QtGui, QtWidgets


class GraphView(QtWidgets.QGraphicsView):

    def __init__(self, scene: QtWidgets.QGraphicsScene, controller, parent=None):
        super().__init__(scene, parent)
        self.controller = controller
        self.setRenderHint(QtGui.QPainter.Antialiasing)
        self.setBackgroundBrush(QtGui.QColor("#0b1026"))

        self._zoom_level = 0
        self.setDragMode(QtWidgets.QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)

        # Optional: show scrollbars only when needed
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)

    def wheelEvent(self, event: QtGui.QWheelEvent):
        """
        Ctrl + mouse wheel => zoom in/out.
        Normal wheel => scroll as usual.
        """
        if event.modifiers() & QtCore.Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta:
                new_level = max(-10, min(20, self._zoom_level + (1 if delta > 0 else -1)))
                factor = 1.15 ** (new_level - self._zoom_level)
                self.scale(factor, factor)
                self._zoom_level = new_level
            event.accept()
        else:
            # default scrolling behaviour
            super().wheelEvent(event)

    def mouseDoubleClickEvent(self, event: QtGui.QMouseEvent):
        pos_in_view = event.position().toPoint()
        scene_pos = self.mapToScene(pos_in_view)
        item = self.itemAt(pos_in_view)

        if event.button() == QtCore.Qt.LeftButton and item is None:
            self.controller.add_node_at(scene_pos.x(), scene_pos.y())
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)
