import sys
from PySide6 import QtWidgets

from controller import GraphExplorerWindow
from ui_theme import apply_dark_palette


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    apply_dark_palette(app)
    win = GraphExplorerWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
