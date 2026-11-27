
"""Draggable nodes and their automatically updated graphical edges."""

import math

from PySide6 import QtCore, QtGui, QtWidgets


class EdgeItem(QtWidgets.QGraphicsLineItem):
    """
    A graphical edge connecting two NodeItem objects.

    - Undirected: thin gray line.
    - Directed: red line with arrow head.
    """

    def __init__(self, source, target, directed=False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.source = source
        self.target = target
        self.directed = directed

        # Draw behind nodes
        self.setZValue(-1)

        self.update_position()
        self.update_style()

    def boundingRect(self) -> QtCore.QRectF:
        line = self.line()
        if line.isNull():
            return QtCore.QRectF()

        # Build basic rect from endpoints
        rect = QtCore.QRectF(line.p1(), line.p2()).normalized()

        # Include the line width and arrowhead in the scene's repaint bounds.
        extra = self.pen().widthF() / 2 + 12.0
        return rect.adjusted(-extra, -extra, extra, extra)

    def set_directed(self, directed: bool):
        self.directed = directed
        self.update_style()
        self.update()

    def update_style(self):
        color = "#ef4444" if self.directed else "#334155"
        pen = QtGui.QPen(QtGui.QColor(color), 2)
        pen.setJoinStyle(QtCore.Qt.RoundJoin)
        self.setPen(pen)

    def update_position(self):
        p1 = self.mapFromItem(self.source, QtCore.QPointF())
        p2 = self.mapFromItem(self.target, QtCore.QPointF())
        line = QtCore.QLineF(p1, p2)

        length = line.length()
        source_radius = self.source.RADIUS
        target_radius = self.target.RADIUS
        if length <= source_radius + target_radius:
            line = QtCore.QLineF(p1, p1)
        else:
            line = QtCore.QLineF(
                line.pointAt(source_radius / length),
                line.pointAt(1.0 - target_radius / length),
            )

        self.setLine(line)

    def paint(self, painter: QtGui.QPainter, option, widget=None):
        """Draw the line and, if directed, an arrow head at the target end."""
        painter.setPen(self.pen())
        painter.drawLine(self.line())

        if not self.directed:
            return

        line = self.line()
        if line.length() == 0:
            return

        # Angle of the line
        angle = math.atan2(-line.dy(), line.dx())

        # Arrow parameters
        arrow_size = 12.0
        arrow_angle = math.pi / 6  # 30 degrees for a sharper arrow
        
        p2 = line.p2()

        # Calculate arrowhead points in screen coordinates.
        arrow_p1 = p2 - QtCore.QPointF(
            math.cos(angle - arrow_angle) * arrow_size,
            -math.sin(angle - arrow_angle) * arrow_size,
        )
        arrow_p2 = p2 - QtCore.QPointF(
            math.cos(angle + arrow_angle) * arrow_size,
            -math.sin(angle + arrow_angle) * arrow_size,
        )

        arrow_head = QtGui.QPolygonF([p2, arrow_p1, arrow_p2])

        painter.setBrush(QtGui.QBrush(self.pen().color()))
        painter.drawPolygon(arrow_head)




class NodeItem(QtWidgets.QGraphicsEllipseItem):

    RADIUS = 18

    def __init__(self, node_id, label, controller, x, y):

        super().__init__(
            -NodeItem.RADIUS,
            -NodeItem.RADIUS,
            NodeItem.RADIUS * 2,
            NodeItem.RADIUS * 2,
        )

        self.id = node_id
        self.label = label
        self.controller = controller
        self.edges = []  # list[EdgeItem]

        # Base appearance
        self.setBrush(QtGui.QBrush(QtGui.QColor("#0b1533")))
        pen = QtGui.QPen(QtGui.QColor("#334155"))
        pen.setWidth(2)
        self.setPen(pen)

        # Draggable + selectable
        self.setFlag(QtWidgets.QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QtWidgets.QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QtWidgets.QGraphicsItem.ItemSendsGeometryChanges, True)

        self.is_visited = False
        self.in_struct = False
        self.is_current = False

        # Label text
        self.text_item = QtWidgets.QGraphicsTextItem(label, parent=self)
        # Let node labels pass mouse presses through to their parent node.
        self.text_item.setAcceptedMouseButtons(QtCore.Qt.NoButton)
        self.text_item.setDefaultTextColor(QtGui.QColor("#cbd5e1"))
        font = QtGui.QFont()
        font.setPointSize(10)
        font.setBold(True)
        self.text_item.setFont(font)
        br = self.text_item.boundingRect()
        self.text_item.setPos(-br.width() / 2, -br.height() / 2)

        self.setPos(x, y)

        self.update_appearance()

    def add_edge(self, edge: EdgeItem):
        self.edges.append(edge)

    def itemChange(self, change, value):

        if change == QtWidgets.QGraphicsItem.ItemPositionHasChanged:
            for e in self.edges:
                e.update_position()
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        if self.controller is not None:
            was_edge_mode = self.controller.edge_mode
            self.controller.handle_node_clicked(self, event)
            if was_edge_mode and event.button() == QtCore.Qt.LeftButton:
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if self.controller is not None:
            self.controller.update_scene_rect()

    def set_state(self, *, visited=None, in_struct=None, current=None):

        if visited is not None:
            self.is_visited = visited
        if in_struct is not None:
            self.in_struct = in_struct
        if current is not None:
            self.is_current = current
        self.update_appearance()

    def update_appearance(self):
        base_color = QtGui.QColor("#0b1533")
        pen = QtGui.QPen()
        pen.setWidth(2)

        if self.is_current:
            pen.setColor(QtGui.QColor("#f59e0b"))  # amber
            base_color = QtGui.QColor("#341a04")
        elif self.is_visited:
            pen.setColor(QtGui.QColor("#3b82f6"))  # blue
        else:
            pen.setColor(QtGui.QColor("#334155"))  # gray

        pen.setStyle(QtCore.Qt.DashLine if self.in_struct else QtCore.Qt.SolidLine)

        self.setBrush(QtGui.QBrush(base_color))
        self.setPen(pen)
