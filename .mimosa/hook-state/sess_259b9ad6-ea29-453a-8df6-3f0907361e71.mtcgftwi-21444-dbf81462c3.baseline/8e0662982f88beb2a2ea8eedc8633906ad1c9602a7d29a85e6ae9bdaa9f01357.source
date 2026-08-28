"""单条任务行：状态圆钮、标题（双击行内编辑）、紧迫标签、截止日期、删除按钮、右键菜单与日历弹窗。"""
from datetime import date, timedelta

from PyQt6.QtCore import (QDate, QEasingCurve, QEvent, QPoint, QPointF, QRectF,
                          QPropertyAnimation, Qt, pyqtProperty, pyqtSignal)
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QCalendarWidget, QDialog, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QMenu, QToolButton,
                             QVBoxLayout, QWidget)

from .. import theme
from ..config import URGENCY_NAMES
from .common import ElidedLabel


class StatusButton(QWidget):
    """任务状态圆钮（○ 未完成 / ✓ 已完成）；点击切换，带缩放弹跳反馈。"""

    toggled = pyqtSignal(bool)

    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._checked = checked
        self._scale = 1.0
        self._hover = False
        self._anims = ()

    def is_checked(self) -> bool:
        return self._checked

    def set_checked(self, checked: bool):
        self._checked = checked
        self.update()

    @pyqtProperty(float)
    def scale(self):
        return self._scale

    @scale.setter
    def scale(self, v: float):
        self._scale = v
        self.update()

    def pop(self):
        """缩放弹跳：先放大再回弹。"""
        big = QPropertyAnimation(self, b"scale", self)
        big.setDuration(110)
        big.setStartValue(1.0)
        big.setEndValue(1.35)
        big.setEasingCurve(QEasingCurve.Type.OutQuad)
        back = QPropertyAnimation(self, b"scale", self)
        back.setDuration(120)
        back.setStartValue(1.35)
        back.setEndValue(1.0)
        back.setEasingCurve(QEasingCurve.Type.InQuad)
        big.finished.connect(back.start)
        big.start()
        self._anims = (big, back)   # 保引用防 GC

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            e.accept()

    def mouseDoubleClickEvent(self, e):
        e.accept()  # 双击勾选钮不应触发行编辑

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton \
                and self.rect().contains(e.position().toPoint()):
            self.set_checked(not self._checked)
            self.pop()
            self.toggled.emit(self._checked)

    def enterEvent(self, _):
        self._hover = True
        self.update()

    def leaveEvent(self, _):
        self._hover = False
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(11, 11)
        p.scale(self._scale, self._scale)
        p.translate(-11, -11)
        pal = theme.palette()
        if self._checked:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["primary"]))
            p.drawEllipse(QRectF(3, 3, 16, 16))
            path = QPainterPath()
            path.moveTo(6.8, 11.4)
            path.lineTo(9.7, 14.2)
            path.lineTo(15.2, 7.8)
            pen = QPen(QColor("#FFFFFF"), 2.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        else:
            color = QColor(pal["primary"] if self._hover else pal["muted"])
            p.setPen(QPen(color, 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QRectF(3, 3, 16, 16))


class DatePopup(QDialog):
    """无边框日历弹窗（点击外部自动关闭），用于修改截止日期。"""

    picked = pyqtSignal(object)   # datetime.date

    def __init__(self, iso_date: str, parent=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        cal = QCalendarWidget(self)
        cal.setGridVisible(False)
        cal.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        cal.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        cal.setSelectedDate(QDate.fromString(iso_date, "yyyy-MM-dd"))
        cal.clicked.connect(self._on_clicked)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.addWidget(cal)

    def _on_clicked(self, qdate: QDate):
        self.picked.emit(date(qdate.year(), qdate.month(), qdate.day()))
        self.close()

    def show_below(self, anchor: QWidget):
        """在 anchor 控件下方弹出，并夹紧到屏幕内。"""
        self.adjustSize()
        scr = anchor.screen().availableGeometry()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height()))
        x = min(max(pos.x(), scr.left() + 8), scr.right() - self.width() - 8)
        y = pos.y()
        if y + self.height() > scr.bottom() - 8:
            y = max(scr.top() + 8,
                    anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 8)
        self.move(x, y)
        self.show()


class TaskItemWidget(QFrame):
    """一行任务。数据本体是 self.task(Task)；修改后通过 changed 通知上层保存。"""

    changed = pyqtSignal(object)                  # self：内容变化
    deleted = pyqtSignal(object)                  # self：请求删除
    drag_requested = pyqtSignal(object, QPoint)   # (self, 全局坐标)：请求开始拖拽排序

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.setObjectName("taskRow")
        self.task = task
        self._editor = None
        self._press_pos = None
        self._removing = False

        row = QHBoxLayout(self)
        row.setContentsMargins(8, 5, 6, 5)
        row.setSpacing(8)

        self.status_btn = StatusButton(task.done, self)
        self.status_btn.toggled.connect(self._on_toggle)
        row.addWidget(self.status_btn)

        self.title = ElidedLabel(task.title, self)
        self.title.setObjectName("taskTitle")
        row.addWidget(self.title, 1)

        self.pill = QLabel(self)
        self.pill.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self.pill)

        self.due_label = QLabel(self)
        self.due_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self.due_label)

        self.del_btn = QToolButton(self)
        self.del_btn.setText("✕")
        self.del_btn.setObjectName("delBtn")
        self.del_btn.setFixedSize(20, 20)
        self.del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.del_btn.setVisible(False)
        self.del_btn.clicked.connect(lambda: self.deleted.emit(self))
        row.addWidget(self.del_btn)

        self.refresh()

    # ---------- 展示刷新 ----------
    def refresh(self):
        """按当前 task 数据与主题刷新全部显示。"""
        t, pal = self.task, theme.palette()
        self.title.setText(t.title)
        f = self.title.font()
        f.setStrikeOut(t.done)                      # 已完成加删除线
        self.title.setFont(f)
        self.title.set_color(pal["muted"] if t.done else None)

        fg = pal[("ok", "warn", "urgent")[t.urgency]]
        self.pill.setText(URGENCY_NAMES[t.urgency])
        self.pill.setStyleSheet(
            f"color: {fg}; background-color: {fg}26; border-radius: 7px;"
            "font-size: 11px; padding: 1px 7px;")
        self._refresh_due(pal)

    def _refresh_due(self, pal):
        t = self.task
        try:
            due = date.fromisoformat(t.due)
        except ValueError:
            due = date.today()
        today = date.today()
        if not t.done and due < today:
            days = (today - due).days
            self.due_label.setText("已逾期" if days <= 1 else f"已逾期 {days} 天")
            self.due_label.setStyleSheet(f"color: {pal['danger']}; font-size: 11px;")
            self.due_label.setToolTip(f"截止日期：{due.isoformat()}")
            return
        if due == today:
            text = "今天"
        elif due == today + timedelta(days=1):
            text = "明天"
        else:
            text = f"{due.month}月{due.day}日"
        self.due_label.setText(text)
        self.due_label.setStyleSheet(f"color: {pal['muted']}; font-size: 11px;")
        self.due_label.setToolTip("")

    def set_task(self, task):
        self.task = task
        self.refresh()

    # ---------- 属性修改 ----------
    def _on_toggle(self, checked: bool):
        self.task.done = checked
        self.refresh()
        self.changed.emit(self)

    def set_urgency(self, level: int):
        if level != self.task.urgency:
            self.task.urgency = level
            self.refresh()
            self.changed.emit(self)

    def set_due(self, d: date):
        self.task.due = d.isoformat()
        self.refresh()
        self.changed.emit(self)

    # ---------- 行内编辑 ----------
    def start_edit(self):
        """双击标题进入行内编辑。"""
        if self._editor is not None or self._removing:
            return
        self._editor = QLineEdit(self.task.title, self)
        self._editor.setObjectName("editInput")
        self._editor.returnPressed.connect(self._commit_edit)
        self._editor.editingFinished.connect(self._commit_edit)   # 失焦也提交
        self._editor.installEventFilter(self)
        lay = self.layout()
        lay.insertWidget(lay.indexOf(self.title), self._editor, 1)
        self.title.hide()
        self.pill.hide()
        self.due_label.hide()
        self.del_btn.hide()
        self._editor.selectAll()
        self._editor.setFocus()

    def _teardown_editor(self):
        ed, self._editor = self._editor, None
        lay = self.layout()
        lay.removeWidget(ed)
        ed.deleteLater()
        self.title.show()
        self.pill.show()
        self.due_label.show()
        self.del_btn.setVisible(self.underMouse())

    def _commit_edit(self):
        if self._editor is None:            # returnPressed 与 editingFinished 可能连发
            return
        text = self._editor.text().strip()
        self._teardown_editor()
        if text and text != self.task.title:
            self.task.title = text
            self.refresh()
            self.changed.emit(self)

    def _cancel_edit(self):
        if self._editor is not None:
            self._teardown_editor()

    def eventFilter(self, obj, ev):
        if obj is self._editor and ev.type() == QEvent.Type.KeyPress \
                and ev.key() == Qt.Key.Key_Escape:
            self._cancel_edit()
            return True
        return super().eventFilter(obj, ev)

    # ---------- 鼠标交互 ----------
    def mousePressEvent(self, e):
        if self._editor is None and e.button() == Qt.MouseButton.LeftButton:
            self._press_pos = e.globalPosition().toPoint()

    def mouseMoveEvent(self, e):
        if self._press_pos is None or self._editor is not None:
            return
        if (e.globalPosition().toPoint() - self._press_pos).manhattanLength() > 6:
            self._press_pos = None
            self.drag_requested.emit(self, e.globalPosition().toPoint())

    def mouseReleaseEvent(self, _):
        self._press_pos = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.start_edit()

    def enterEvent(self, _):
        if self._editor is None:
            self.del_btn.setVisible(True)

    def leaveEvent(self, _):
        self.del_btn.setVisible(False)

    def contextMenuEvent(self, e):
        """右键菜单：编辑 / 紧迫程度 / 截止日期 / 删除。"""
        menu = QMenu(self)
        act_edit = menu.addAction("编辑")
        urg_menu = menu.addMenu("紧迫程度")
        urg_acts = []
        for level, label in enumerate(("🟢 普通", "🟡 较急", "🔴 紧急")):
            act = urg_menu.addAction(label)
            act.setCheckable(True)
            act.setChecked(self.task.urgency == level)
            urg_acts.append(act)
        act_due = menu.addAction("修改截止日期…")
        menu.addSeparator()
        act_del = menu.addAction("删除任务")

        chosen = menu.exec(e.globalPos())
        if chosen is act_edit:
            self.start_edit()
        elif chosen in urg_acts:
            self.set_urgency(urg_acts.index(chosen))
        elif chosen is act_due:
            pop = DatePopup(self.task.due, self)
            pop.picked.connect(self.set_due)
            pop.show_below(self)
        elif chosen is act_del:
            self.deleted.emit(self)
