"""顶部标题栏：日期 + 进度条 + 操作按钮；同时作为窗口拖拽区域。"""
from datetime import date

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout

from .common import Progressbar

_WEEKDAYS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")


class HeaderWidget(QFrame):
    drag_started = pyqtSignal(QPoint)      # 参数：全局坐标
    drag_moved = pyqtSignal(QPoint)
    drag_finished = pyqtSignal()
    settings_clicked = pyqtSignal(object)  # 参数：设置按钮（作为弹出菜单锚点）
    hide_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(56)
        self._dragging = False

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 8, 6)
        row.setSpacing(8)

        info = QVBoxLayout()
        info.setSpacing(5)
        self.date_label = QLabel(self)
        self.date_label.setObjectName("dateTitle")
        self.progress_bar = Progressbar(self)
        info.addWidget(self.date_label)
        info.addWidget(self.progress_bar)
        row.addLayout(info, 1)

        self.count_label = QLabel("0/0", self)
        self.count_label.setObjectName("progressText")
        row.addWidget(self.count_label)

        for text, slot in (("⚙", self._on_settings), ("—", self._on_hide)):
            btn = QToolButton(self)
            btn.setText(text)
            btn.setFixedSize(26, 26)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(slot)
            row.addWidget(btn)
            if text == "⚙":
                self.btn_settings = btn

    def _on_settings(self):
        self.settings_clicked.emit(self.btn_settings)

    def _on_hide(self):
        self.hide_requested.emit()

    def set_date(self, d: date):
        self.date_label.setText(f"{d.month}月{d.day}日 {_WEEKDAYS[d.weekday()]}")

    def set_progress(self, done: int, total: int):
        self.count_label.setText(f"{done}/{total}")
        self.progress_bar.set_progress(done / total if total else 0.0)

    # ---- 拖动标题栏移动窗口 ----
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.drag_started.emit(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self._dragging:
            self.drag_moved.emit(e.globalPosition().toPoint())

    def mouseReleaseEvent(self, e):
        if self._dragging:
            self._dragging = False
            self.drag_finished.emit()
