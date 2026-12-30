"""Draws logo.png and launcher.ico (a cyan kestrel on dark slate)."""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen, QPolygonF

app = QGuiApplication([])
image = QImage(256, 256, QImage.Format.Format_ARGB32)
image.fill(Qt.GlobalColor.transparent)
p = QPainter(image)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setBrush(QColor("#161920"))
p.setPen(QPen(QColor("#22e4ff"), 8))
p.drawRoundedRect(8, 8, 240, 240, 56, 56)
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(QColor("#22e4ff"))
points = [(128, 96), (222, 56), (190, 116), (146, 138), (164, 204), (128, 180), (92, 204), (110, 138), (66, 116), (34, 56)]
p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
p.drawEllipse(QPointF(128, 90), 17, 19)
p.end()
image.save("logo.png")
image.save("launcher.ico")
