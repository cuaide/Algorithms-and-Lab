from PySide6 import QtGui


def apply_dark_palette(app):
    palette = QtGui.QPalette()

    palette.setColor(QtGui.QPalette.Window, QtGui.QColor(15, 23, 42))        # bg
    palette.setColor(QtGui.QPalette.WindowText, QtGui.QColor(229, 231, 235)) # text
    palette.setColor(QtGui.QPalette.Base, QtGui.QColor(15, 23, 42))
    palette.setColor(QtGui.QPalette.AlternateBase, QtGui.QColor(15, 23, 42))
    palette.setColor(QtGui.QPalette.ToolTipBase, QtGui.QColor(15, 23, 42))
    palette.setColor(QtGui.QPalette.ToolTipText, QtGui.QColor(229, 231, 235))
    palette.setColor(QtGui.QPalette.Text, QtGui.QColor(229, 231, 235))
    palette.setColor(QtGui.QPalette.Button, QtGui.QColor(17, 24, 39))
    palette.setColor(QtGui.QPalette.ButtonText, QtGui.QColor(229, 231, 235))
    palette.setColor(QtGui.QPalette.BrightText, QtGui.QColor(239, 68, 68))
    palette.setColor(QtGui.QPalette.Highlight, QtGui.QColor(37, 99, 235))
    palette.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor(255, 255, 255))

    app.setPalette(palette)
