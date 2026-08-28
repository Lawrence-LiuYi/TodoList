"""通用自绘小部件：省略号文本标签、圆角进度条。"""
from PyQt6.QtCore import QEasingCurve, QRectF, QSize, QPropertyAnimation, pyqtProperty, Qt
from PyQt6.QtGui import QColor, QFontMetrics, QPainter
from PyQt6.QtWidgets import QSizePolicy, QWidget

from .. import theme


class ElidedLabel(QWidget):
    """宽度不足时自动显示省略号的纯展示文本；对鼠标事件透明（事件穿透给父级）。"""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._text = text
        self._color = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def setText(self, text: str) -> None:
        self._text = text
        self.setToolTip(text if len(text) > 32 else "")
        self.update()

    def text(self) -> str:
        return self._text

    def set_color(self, color) -> None:
        """None 表示使用主题文字色。"""
        self._color = QColor(color) if color else None
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(60, QFontMetrics(self.font()).height() + 4)

    def minimumSizeHint(self) -> QSize:
        return QSize(24, QFontMetrics(self.font()).height() + 4)

    def paintEvent(self, _):
        p = QPainter(self)
        fm = QFontMetrics(self.font())
        elided = fm.elidedText(self._text, Qt.TextElideMode.ElideRight, max(12, self.width()))
        p.setPen(self._color or QColor(theme.palette()["text"]))
        p.drawText(self.rect(),
                   int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                   elided)


class Progressbar(QWidget):
    """圆角进度条；value 为 0~1 的可动画属性，进度变化时平滑过渡。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(6)
        self._value = 0.0
        self._anim = None

    @pyqtProperty(float)
    def value(self):
        return self._value

    @value.setter
    def value(self, v: float):
        self._value = v
        self.update()

    def set_progress(self, v: float, animate: bool = True) -> None:
        v = max(0.0, min(1.0, v))
        if not animate:
            self.value = v
            return
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(240)
        self._anim.setStartValue(self._value)
        self._anim.setEndValue(v)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(lambda: setattr(self, "_anim", None))
        self._anim.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = theme.palette()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal["track"]))
        p.drawRoundedRect(QRectF(0, 0, self.width(), 6), 3, 3)
        w = self.width() * self._value
        if w >= 3:
            p.setBrush(QColor(pal["primary"]))
            p.drawRoundedRect(QRectF(0, 0, w, 6), 3, 3)
