"""任务列表容器：行增删淡入淡出动画、拖拽排序（浮动快照 + 占位符）、边缘自动滚动。"""
from PyQt6.QtCore import (QEasingCurve, QParallelAnimationGroup, QPoint,
                          QPropertyAnimation, QTimer, pyqtSignal)
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QLabel, QScrollArea, QVBoxLayout, QWidget

from .task_item import TaskItemWidget

_QWIDGETSIZE_MAX = 16777215


class TaskListWidget(QWidget):
    tasks_changed = pyqtSignal()

    def __init__(self, scroll: QScrollArea, parent=None):
        super().__init__(parent)
        self._scroll = scroll
        self.vbox = QVBoxLayout(self)
        self.vbox.setContentsMargins(2, 2, 4, 6)
        self.vbox.setSpacing(2)
        self.vbox.addStretch(1)   # 底部弹簧：任务靠上排列

        self._drag_row = None
        self._placeholder = None
        self._ghost = None
        self._drag_offset = QPoint()
        self._autoscroll_dir = 0
        self._autoscroll_timer = QTimer(self)
        self._autoscroll_timer.setInterval(16)
        self._autoscroll_timer.timeout.connect(self._auto_scroll_tick)

    # ---------- 数据 <-> 视图 ----------
    def rows(self):
        out = []
        for i in range(self.vbox.count()):
            w = self.vbox.itemAt(i).widget()
            if isinstance(w, TaskItemWidget):
                out.append(w)
        return out

    def tasks(self):
        """按当前布局顺序返回全部任务。"""
        return [r.task for r in self.rows()]

    def set_tasks(self, tasks):
        for r in self.rows():
            self.vbox.removeWidget(r)
            r.deleteLater()
        for t in tasks:
            self.vbox.insertWidget(self.vbox.count() - 1, self._build_row(t))

    def add_task(self, task, animate=True):
        """新任务插入到顶部，带淡入 + 展开动画。"""
        row = self._build_row(task)
        self.vbox.insertWidget(0, row)
        if animate:
            self._animate_in(row)
        self.tasks_changed.emit()
        return row

    def remove_row(self, row):
        if row._removing:
            return
        row._removing = True
        self._animate_out(row)

    def refresh_all(self):
        """主题切换后刷新所有行的自绘颜色。"""
        for r in self.rows():
            r.refresh()

    def _build_row(self, task) -> TaskItemWidget:
        row = TaskItemWidget(task)
        row.changed.connect(lambda _row: self.tasks_changed.emit())
        row.deleted.connect(self.remove_row)
        row.drag_requested.connect(self.begin_drag)
        return row

    # ---------- 增删动画（淡入淡出 + 高度展开/收拢） ----------
    def _animate_in(self, row):
        target_h = row.sizeHint().height()
        row.setMaximumHeight(0)
        eff = QGraphicsOpacityEffect(row)
        eff.setOpacity(0.0)
        row.setGraphicsEffect(eff)
        grow = QPropertyAnimation(row, b"maximumHeight", row)
        grow.setDuration(200)
        grow.setStartValue(0)
        grow.setEndValue(target_h)
        grow.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade = QPropertyAnimation(eff, b"opacity", row)
        fade.setDuration(200)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        grp = QParallelAnimationGroup(row)
        grp.addAnimation(grow)
        grp.addAnimation(fade)
        grp.finished.connect(lambda: self._finish_in(row))
        grp.start()
        row._add_anim = grp

    def _finish_in(self, row):
        row.setMaximumHeight(_QWIDGETSIZE_MAX)
        row.setGraphicsEffect(None)   # 移除透明度效果

    def _animate_out(self, row):
        eff = QGraphicsOpacityEffect(row)
        eff.setOpacity(1.0)
        row.setGraphicsEffect(eff)
        shrink = QPropertyAnimation(row, b"maximumHeight", row)
        shrink.setDuration(220)
        shrink.setStartValue(row.height())
        shrink.setEndValue(0)
        shrink.setEasingCurve(QEasingCurve.Type.InCubic)
        fade = QPropertyAnimation(eff, b"opacity", row)
        fade.setDuration(220)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.InCubic)
        grp = QParallelAnimationGroup(row)
        grp.addAnimation(shrink)
        grp.addAnimation(fade)
        grp.finished.connect(lambda: self._finish_out(row))
        grp.start()
        row._remove_anim = grp

    def _finish_out(self, row):
        self.vbox.removeWidget(row)
        row.setParent(None)
        row.deleteLater()
        self.tasks_changed.emit()

    # ---------- 拖拽排序 ----------
    def begin_drag(self, row, global_pos):
        """按住行拖动：原位置放占位符，行本体隐藏，用快照跟随鼠标。"""
        if self._drag_row is not None:
            return
        self._drag_row = row
        self._drag_offset = global_pos - row.mapToGlobal(QPoint(0, 0))
        self._placeholder = QWidget(self)
        self._placeholder.setFixedSize(row.size())
        self.vbox.insertWidget(self.vbox.indexOf(row), self._placeholder)
        ghost_pix = row.grab()
        row.hide()
        self._ghost = QLabel(self)
        self._ghost.setPixmap(ghost_pix)
        eff = QGraphicsOpacityEffect(self._ghost)
        eff.setOpacity(0.85)
        self._ghost.setGraphicsEffect(eff)
        self._ghost.show()
        self._ghost.raise_()
        self._update_drag(global_pos)
        self.grabMouse()          # 后续鼠标事件统一交给列表处理
        self._autoscroll_timer.start()

    def mouseMoveEvent(self, e):
        if self._drag_row is not None:
            self._update_drag(e.globalPosition().toPoint())

    def mouseReleaseEvent(self, _):
        if self._drag_row is not None:
            self._end_drag()

    def _update_drag(self, global_pos):
        top_left = self.mapFromGlobal(global_pos - self._drag_offset)
        self._ghost.move(top_left)
        # 计算插入位置：统计中心点在鼠标上方的行数
        target = self._target_index(top_left.y() + self._ghost.height() // 2)
        if target != self.vbox.indexOf(self._placeholder):
            self.vbox.removeWidget(self._placeholder)
            self.vbox.insertWidget(target, self._placeholder)
        # 靠近视口上下边缘时自动滚动
        vpos = self._scroll.viewport().mapFromGlobal(global_pos)
        if vpos.y() < 28:
            self._autoscroll_dir = -1
        elif vpos.y() > self._scroll.viewport().height() - 28:
            self._autoscroll_dir = 1
        else:
            self._autoscroll_dir = 0

    def _target_index(self, content_y: int) -> int:
        count = 0
        for r in self.rows():
            if r is self._drag_row:
                continue
            if content_y > r.geometry().center().y():
                count += 1
        return count

    def _auto_scroll_tick(self):
        if self._drag_row is None or self._autoscroll_dir == 0:
            return
        sb = self._scroll.verticalScrollBar()
        sb.setValue(sb.value() + self._autoscroll_dir * 10)

    def _end_drag(self):
        row, self._drag_row = self._drag_row, None
        self._autoscroll_timer.stop()
        self._autoscroll_dir = 0
        idx = self.vbox.indexOf(self._placeholder)
        self.vbox.removeWidget(self._placeholder)
        self._placeholder.deleteLater()
        self._placeholder = None
        self.vbox.insertWidget(idx, row)
        row.show()
        self._ghost.deleteLater()
        self._ghost = None
        self.releaseMouse()
        self.tasks_changed.emit()
