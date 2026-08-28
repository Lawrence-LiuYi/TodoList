"""主窗口：无边框、圆角半透明（毛玻璃）+ 贴边收起/滑出核心交互 + 边缘缩放热区。

贴边状态机：
  未贴边 --拖到屏幕左/右/顶边缘(<=10px)--> 贴边收起（滑出屏幕只留 5px 触发条）
  贴边收起 --鼠标移入触发条--> 带动画滑入展开
  贴边展开 --鼠标移出窗口 1.5s--> 自动收回
  贴边展开 --拖离边缘(>30px)--> 解除贴边，恢复普通窗口
"""
import sys
from datetime import date

from PyQt6.QtCore import (QEasingCurve, QEvent, QPoint, QRect,
                          QPropertyAnimation, QTimer, Qt)
from PyQt6.QtGui import QCursor, QGuiApplication, QMouseEvent
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
                             QLineEdit, QMenu, QScrollArea, QToolButton,
                             QVBoxLayout, QWidget)

from . import autostart, blur, theme
from .config import (ANIM_MS, DEFAULT_SIZE, EXPAND_DELAY, MIN_SIZE,
                     RESIZE_GRIP, SNAP_RELEASE, SNAP_THRESHOLD, STRIP_WIDTH)
from .storage import Storage, Task
from .widgets.header import HeaderWidget
from .widgets.task_list import TaskListWidget

_SNAP_SIDES = ("left", "right", "top")

_RESIZE_CURSORS = {
    "l": Qt.CursorShape.SizeHorCursor,
    "r": Qt.CursorShape.SizeHorCursor,
    "t": Qt.CursorShape.SizeVerCursor,
    "b": Qt.CursorShape.SizeVerCursor,
    "tl": Qt.CursorShape.SizeFDiagCursor,
    "br": Qt.CursorShape.SizeFDiagCursor,
    "tr": Qt.CursorShape.SizeBDiagCursor,
    "bl": Qt.CursorShape.SizeBDiagCursor,
}


class MainWindow(QWidget):
    def __init__(self, storage: Storage, tasks, settings: dict):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.storage = storage
        self.settings = settings
        self.settings.setdefault("theme", "light")
        self.settings.setdefault("blur", True)

        # --- 贴边 / 交互状态 ---
        self.snap_side = None       # None / "left" / "right" / "top"
        self.is_collapsed = False
        self._anim = None
        self._dragging = False
        self._drag_offset = QPoint()
        self._snap_armed = True     # 拖拽中是否允许触发贴边（从贴边态拖出需先离开释放区）
        self._resizing = None
        self._resize_origin = QPoint()
        self._resize_geo = None

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(*MIN_SIZE)

        root = QFrame(self)
        root.setObjectName("root")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(root)

        col = QVBoxLayout(root)
        col.setContentsMargins(12, 4, 12, 10)
        col.setSpacing(8)

        self.header = HeaderWidget(root)
        col.addWidget(self.header)

        # 添加输入行
        input_row = QHBoxLayout()
        input_row.setSpacing(6)
        self.input = QLineEdit(root)
        self.input.setPlaceholderText("添加待办，回车确认")
        self.input.returnPressed.connect(self._add_from_input)
        input_row.addWidget(self.input, 1)
        self.btn_add = QToolButton(root)
        self.btn_add.setObjectName("btnAdd")
        self.btn_add.setText("＋")
        self.btn_add.setFixedSize(32, 32)
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self._add_from_input)
        input_row.addWidget(self.btn_add)
        col.addLayout(input_row)

        # 任务列表
        self.scroll = QScrollArea(root)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # 注意：应用级 QSS 的 QScrollArea{background:transparent} 不生效，
        # 必须用部件级样式表，否则系统深色模式下滚动区会呈现调色板深色底
        self.scroll.setStyleSheet("background: transparent; border: none;")
        self.list = TaskListWidget(self.scroll)
        self.scroll.setWidget(self.list)
        col.addWidget(self.scroll, 1)

        # 空状态提示（与列表互斥显示）
        self.empty_label = QLabel("今天没有待办，好好休息 ☕", root)
        self.empty_label.setObjectName("emptyLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(self.empty_label, 1)

        # 鼠标移出后延迟收回的计时器
        self._collapse_timer = QTimer(self)
        self._collapse_timer.setSingleShot(True)
        self._collapse_timer.setInterval(EXPAND_DELAY)
        self._collapse_timer.timeout.connect(self._auto_collapse)

        # 无边框窗口缩放热区的光标形状轮询
        self._cursor_timer = QTimer(self)
        self._cursor_timer.setInterval(120)
        self._cursor_timer.timeout.connect(self._update_cursor)

        # 信号连接
        self.header.drag_started.connect(self._drag_start)
        self.header.drag_moved.connect(self._drag_move)
        self.header.drag_finished.connect(self._drag_end)
        self.header.settings_clicked.connect(self._open_settings_menu)
        self.header.hide_requested.connect(self.hide)
        self.list.tasks_changed.connect(self._on_tasks_changed)

        # 应用级事件过滤：窗口边缘缩放热区（在子控件收到事件前拦截）
        app = QApplication.instance()
        if app:
            app.installEventFilter(self)

        # 恢复数据与窗口位置
        self.list.set_tasks(tasks)
        self.header.set_date(date.today())
        self._refresh_header()
        self._restore_geometry()

    # ================= 贴边收起 / 滑出（核心） =================
    def _screen_geom(self) -> QRect:
        """窗口当前所在屏幕的可用区域（排除任务栏）；用多个探针点防止中心点在屏外。"""
        geo = self.frameGeometry()
        for pt in (geo.center(),
                   geo.topLeft() + QPoint(3, 3),
                   geo.topRight() + QPoint(-3, 3),
                   geo.bottomLeft() + QPoint(3, -3),
                   geo.bottomRight() + QPoint(-3, -3)):
            scr = QGuiApplication.screenAt(pt)
            if scr:
                return scr.availableGeometry()
        return QGuiApplication.primaryScreen().availableGeometry()

    def _collapsed_geometry(self, side: str) -> QRect:
        """收起后的位置：滑出屏幕，只留 STRIP_WIDTH 像素触发条。"""
        scr = self._screen_geom()
        g = self.geometry()
        w, h = g.width(), g.height()
        if side == "left":
            x = scr.left() - w + STRIP_WIDTH
            y = min(max(g.y(), scr.top()), scr.bottom() - STRIP_WIDTH + 1)
        elif side == "right":
            x = scr.right() - STRIP_WIDTH + 1
            y = min(max(g.y(), scr.top()), scr.bottom() - STRIP_WIDTH + 1)
        else:  # top
            x = min(max(g.x(), scr.left()), scr.right() - STRIP_WIDTH + 1)
            y = scr.top() - h + STRIP_WIDTH
        return QRect(x, y, w, h)

    def _expanded_geometry(self, side: str) -> QRect:
        """展开后的位置：紧贴对应边缘。"""
        scr = self._screen_geom()
        g = self.geometry()
        w, h = g.width(), g.height()
        if side == "left":
            x = scr.left()
        elif side == "right":
            x = scr.right() - w + 1
        else:  # top
            x = min(max(g.x(), scr.left()), scr.right() - w + 1)
        if side == "top":
            y = scr.top()
        else:
            y = min(max(g.y(), scr.top()), scr.bottom() - h + 1)
        return QRect(x, y, w, h)

    @property
    def _animating(self) -> bool:
        return self._anim is not None

    def _stop_anim(self):
        if self._anim is not None:
            self._anim.stop()
            self._anim = None

    def _animate_to(self, target: QRect, ease_out: bool):
        """窗口位移动画：ease_out=True 弹出(OutCubic)，False 收起(InCubic)。"""
        self._stop_anim()
        anim = QPropertyAnimation(self, b"geometry", self)
        anim.setDuration(ANIM_MS)
        anim.setStartValue(self.geometry())
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic if ease_out
                            else QEasingCurve.Type.InCubic)
        anim.finished.connect(lambda: setattr(self, "_anim", None))
        self._anim = anim
        anim.start()

    def snap_to(self, side: str):
        """贴边并收起。"""
        self._dragging = False
        self.snap_side = side
        self.is_collapsed = True
        self._animate_to(self._collapsed_geometry(side), ease_out=False)
        self._save_window_state()

    def expand(self):
        """鼠标移入触发条：带动画滑入展开。"""
        if not self.snap_side:
            return
        self._collapse_timer.stop()
        self.is_collapsed = False
        self._animate_to(self._expanded_geometry(self.snap_side), ease_out=True)

    def collapse(self):
        """收回贴边状态。"""
        if not self.snap_side or self.is_collapsed:
            return
        self.is_collapsed = True
        self._animate_to(self._collapsed_geometry(self.snap_side), ease_out=False)

    def _auto_collapse(self):
        if not self.snap_side or self.is_collapsed:
            return
        if self.isActiveWindow():   # 正在输入等交互中，稍后重试
            self._collapse_timer.start()
            return
        self.collapse()

    # ================= 标题栏拖动窗口 =================
    def _drag_start(self, gpos: QPoint):
        if self._resizing:
            return
        self._stop_anim()
        self.is_collapsed = False
        self._dragging = True
        self._snap_armed = self.snap_side is None
        self._drag_offset = gpos - self.frameGeometry().topLeft()
        self._collapse_timer.stop()

    def _drag_move(self, gpos: QPoint):
        if not self._dragging:
            return
        self.move(gpos - self._drag_offset)
        scr = self._screen_geom()
        g = self.frameGeometry()
        near = (g.left() - scr.left() <= SNAP_RELEASE
                or scr.right() - g.right() <= SNAP_RELEASE
                or g.top() - scr.top() <= SNAP_RELEASE)
        if not self._snap_armed:
            # 从贴边态开始拖动：先离开释放区才解除贴边（避免一拖就被回吸）
            if near:
                return
            self._snap_armed = True
            if self.snap_side:
                self.snap_side = None
                self._save_window_state()
        # 距边缘 <= 10px：自动贴边收起
        if g.left() - scr.left() <= SNAP_THRESHOLD:
            return self.snap_to("left")
        if scr.right() - g.right() <= SNAP_THRESHOLD:
            return self.snap_to("right")
        if g.top() - scr.top() <= SNAP_THRESHOLD:
            return self.snap_to("top")

    def _drag_end(self):
        if not self._dragging:
            return
        self._dragging = False
        # 快速甩动结束时鼠标可能已在窗口外：直接安排收回计时
        if self.snap_side and not self.is_collapsed \
                and not self.frameGeometry().contains(QCursor.pos()):
            self._collapse_timer.start()
        self._save_window_state()

    # ================= 无边框窗口缩放（应用级事件过滤） =================
    def _zone_at(self, gpos: QPoint):
        """光标位于窗口边缘热区时返回缩放方向（如 "l"、"tr"），否则 None。"""
        local = gpos - self.frameGeometry().topLeft()
        m = RESIZE_GRIP
        z = ""
        if local.x() <= m:
            z += "l"
        if local.x() >= self.width() - 1 - m:
            z += "r"
        if local.y() <= m:
            z += "t"
        if local.y() >= self.height() - 1 - m:
            z += "b"
        return z or None

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseMove and self._resizing:
            if isinstance(ev, QMouseEvent):
                self._do_resize(ev.globalPosition().toPoint())
            return True
        if t == QEvent.Type.MouseButtonRelease and self._resizing:
            self._resizing = None
            self._save_window_state()
            return False   # 交还原控件以释放隐式鼠标抓取
        if (t == QEvent.Type.MouseButtonPress and isinstance(ev, QMouseEvent)
                and ev.button() == Qt.MouseButton.LeftButton
                and self._resizing is None and self.isVisible()
                and not self.is_collapsed and not self._animating
                and not self._dragging
                and self.frameGeometry().contains(ev.globalPosition().toPoint())):
            zone = self._zone_at(ev.globalPosition().toPoint())
            if zone:
                self._resizing = zone
                self._resize_origin = ev.globalPosition().toPoint()
                self._resize_geo = self.geometry()
                return False   # 放行以形成隐式鼠标抓取，后续 Move 在上方拦截
        return super().eventFilter(obj, ev)

    def _do_resize(self, gpos: QPoint):
        z = self._resizing
        g0 = self._resize_geo
        dx = gpos.x() - self._resize_origin.x()
        dy = gpos.y() - self._resize_origin.y()
        minw, minh = MIN_SIZE
        x, y, w, h = g0.x(), g0.y(), g0.width(), g0.height()
        if "l" in z:
            nx = min(g0.x() + dx, g0.right() - minw + 1)
            w = g0.right() - nx + 1
            x = nx
        if "r" in z:
            w = max(minw, g0.width() + dx)
        if "t" in z:
            ny = min(g0.y() + dy, g0.bottom() - minh + 1)
            h = g0.bottom() - ny + 1
            y = ny
        if "b" in z:
            h = max(minh, g0.height() + dy)
        self.setGeometry(x, y, w, h)
        self._clamp_into_screen()

    def _clamp_into_screen(self):
        """保证窗口至少留出一条触发条的宽度在屏幕内，防止整个被拖出。"""
        scr = self._screen_geom()
        g = self.geometry()
        x = min(max(g.x(), scr.left() - g.width() + STRIP_WIDTH),
                scr.right() - STRIP_WIDTH + 1)
        y = min(max(g.y(), scr.top() - g.height() + STRIP_WIDTH),
                scr.bottom() - STRIP_WIDTH + 1)
        if (x, y) != (g.x(), g.y()):
            self.move(x, y)

    def _update_cursor(self):
        h = self.windowHandle()
        if h is None:
            return
        shape = Qt.CursorShape.ArrowCursor
        if self._resizing:
            shape = _RESIZE_CURSORS.get(self._resizing, shape)
        elif self.isVisible() and not self.is_collapsed \
                and not self._dragging and not self._animating:
            shape = _RESIZE_CURSORS.get(self._zone_at(QCursor.pos()), shape)
        if h.cursor().shape() != shape:
            h.setCursor(shape)

    # ================= Qt 事件：hover 弹出 / 离开延迟收回 =================
    def enterEvent(self, _):
        if self.snap_side and self.is_collapsed and not self._dragging:
            self.expand()

    def leaveEvent(self, _):
        if (self.snap_side and not self.is_collapsed
                and not self._dragging and not self._resizing):
            self._collapse_timer.start()

    def mousePressEvent(self, e):
        # 收起状态下点击触发条也可弹出
        if self.snap_side and self.is_collapsed \
                and e.button() == Qt.MouseButton.LeftButton:
            self.expand()
        super().mousePressEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        self._cursor_timer.start()
        self._apply_blur()

    def hideEvent(self, e):
        self._cursor_timer.stop()
        self._collapse_timer.stop()
        super().hideEvent(e)

    def closeEvent(self, e):
        self.save_on_quit()
        super().closeEvent(e)

    # ================= 任务增删与持久化 =================
    def _add_from_input(self):
        title = self.input.text().strip()
        if not title:
            return
        self.list.add_task(Task.new(title))
        self.input.clear()
        self.input.setFocus()

    def _on_tasks_changed(self):
        self._refresh_header()
        self._save()

    def _refresh_header(self):
        tasks = self.list.tasks()
        done = sum(1 for t in tasks if t.done)
        self.header.set_progress(done, len(tasks))
        self.empty_label.setVisible(not tasks)
        self.scroll.setVisible(bool(tasks))

    def _save(self):
        self.storage.save(self.list.tasks(), self.settings)

    def _save_window_state(self):
        g = self.geometry()
        self.settings["window"] = {"x": g.x(), "y": g.y(),
                                   "w": g.width(), "h": g.height(),
                                   "snap_side": self.snap_side}
        self._save()

    def save_on_quit(self):
        self._save_window_state()

    def _restore_geometry(self):
        w = self.settings.get("window") or {}
        self.resize(int(w.get("w", DEFAULT_SIZE[0])), int(w.get("h", DEFAULT_SIZE[1])))
        scr = QGuiApplication.primaryScreen().availableGeometry()
        x = int(w.get("x", scr.right() - self.width() - 60))
        y = int(w.get("y", scr.top() + 120))
        x = min(max(x, scr.left() - self.width() + 80), scr.right() - 80 + 1)
        y = min(max(y, scr.top()), scr.bottom() - 80 + 1)
        self.move(x, y)
        side = w.get("snap_side")
        if side in _SNAP_SIDES:
            self.snap_side = side
            self.setGeometry(self._expanded_geometry(side))

    # ================= 显示 / 隐藏 =================
    def toggle_from_tray(self):
        if self.isVisible():
            self.hide()
        else:
            self._present()

    def toggle_from_hotkey(self):
        if self.isVisible() and self.isActiveWindow():
            self.hide()
        else:
            self._present()

    def _present(self):
        self.show()
        if self.snap_side and self.is_collapsed:
            self.expand()
        self.raise_()
        self.activateWindow()

    # ================= 毛玻璃 / 设置 =================
    def _apply_blur(self):
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
        except Exception:
            return
        if not self.settings.get("blur", True):
            blur.disable_blur(hwnd)
            return
        dark = theme.current() == "dark"
        blur.enable_blur(hwnd, rgb=(0, 0, 0) if dark else (255, 255, 255),
                         alpha=0x60 if dark else 0x46)

    def set_setting(self, key: str, value):
        self.settings[key] = value
        if key == "theme":
            theme.apply_theme(QApplication.instance(), value)
            self.list.refresh_all()
            self._apply_blur()
        elif key == "blur":
            self._apply_blur()
        elif key == "ontop":
            self._set_ontop(value)
        elif key == "autostart":
            autostart.set_enabled(value)
        self._save()

    def _set_ontop(self, on: bool):
        was_collapsed = self.is_collapsed
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on)
        if was_visible:
            self.show()
            if was_collapsed and self.snap_side:
                self.is_collapsed = False
                self.expand()

    def _open_settings_menu(self, anchor):
        m = QMenu(self)
        act_light = m.addAction("☀ 浅色主题")
        act_light.setCheckable(True)
        act_light.setChecked(theme.current() == "light")
        act_dark = m.addAction("🌙 深色主题")
        act_dark.setCheckable(True)
        act_dark.setChecked(theme.current() == "dark")
        m.addSeparator()
        act_blur = m.addAction("毛玻璃背景")
        act_blur.setCheckable(True)
        act_blur.setChecked(bool(self.settings.get("blur", True)))
        act_top = m.addAction("窗口置顶")
        act_top.setCheckable(True)
        act_top.setChecked(bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
        act_auto = m.addAction("开机自启")
        act_auto.setCheckable(True)
        act_auto.setChecked(autostart.is_enabled())
        m.addSeparator()
        hint = m.addAction("全局热键 Alt+T：唤出 / 隐藏")
        hint.setEnabled(False)

        chosen = m.exec(anchor.mapToGlobal(QPoint(0, anchor.height() + 4)))
        if chosen is act_light:
            self.set_setting("theme", "light")
        elif chosen is act_dark:
            self.set_setting("theme", "dark")
        elif chosen is act_blur:
            self.set_setting("blur", act_blur.isChecked())
        elif chosen is act_top:
            self.set_setting("ontop", act_top.isChecked())
        elif chosen is act_auto:
            self.set_setting("autostart", act_auto.isChecked())
