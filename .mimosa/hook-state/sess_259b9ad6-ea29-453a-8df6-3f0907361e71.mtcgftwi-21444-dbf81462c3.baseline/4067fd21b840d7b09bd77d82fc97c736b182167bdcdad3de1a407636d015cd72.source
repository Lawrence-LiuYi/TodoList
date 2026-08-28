"""系统托盘图标与菜单（图标为程序内绘制，无需外部资源文件）。"""
from PyQt6.QtCore import QObject, QPointF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import autostart, theme


def make_icon() -> QIcon:
    """绘制一枚蓝色圆角方块 + 白色对勾的应用/托盘图标。"""
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#3B82F6"))
    p.drawRoundedRect(4, 4, 56, 56, 16, 16)
    pen = QPen(QColor("#FFFFFF"), 6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.drawPolyline(QPolygonF([QPointF(18, 33), QPointF(28, 43), QPointF(46, 23)]))
    p.end()
    return QIcon(pm)


class TrayController(QObject):
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window = window
        self.icon = QSystemTrayIcon(make_icon(), self)
        self.icon.setToolTip("TodoList（Alt+T 唤出 / 隐藏）")

        self.menu = QMenu()
        act_show = self.menu.addAction("显示 / 隐藏窗口")
        act_show.triggered.connect(window.toggle_from_tray)
        self.menu.addSeparator()

        self.act_dark = self.menu.addAction("深色主题")
        self.act_dark.setCheckable(True)
        self.act_dark.triggered.connect(
            lambda checked: window.set_setting("theme", "dark" if checked else "light"))
        self.act_blur = self.menu.addAction("毛玻璃背景")
        self.act_blur.setCheckable(True)
        self.act_blur.triggered.connect(
            lambda checked: window.set_setting("blur", checked))
        self.act_top = self.menu.addAction("窗口置顶")
        self.act_top.setCheckable(True)
        self.act_top.triggered.connect(
            lambda checked: window.set_setting("ontop", checked))
        self.act_auto = self.menu.addAction("开机自启")
        self.act_auto.setCheckable(True)
        self.act_auto.triggered.connect(
            lambda checked: window.set_setting("autostart", checked))
        self.menu.addSeparator()

        act_quit = self.menu.addAction("退出")
        act_quit.triggered.connect(lambda: QApplication.instance().quit())
        self.menu.aboutToShow.connect(self.refresh)   # 每次打开菜单刷新勾选态

        self.icon.setContextMenu(self.menu)
        self.icon.activated.connect(self._on_activated)
        self.icon.show()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:   # 左键单击
            self.window.toggle_from_tray()

    def refresh(self):
        s = self.window.settings
        self.act_dark.setChecked(theme.current() == "dark")
        self.act_blur.setChecked(bool(s.get("blur", True)))
        self.act_top.setChecked(
            bool(self.window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
        self.act_auto.setChecked(autostart.is_enabled())

    def notify(self, title: str, body: str, msecs: int = 3000):
        self.icon.showMessage(title, body,
                              QSystemTrayIcon.MessageIcon.Information, msecs)
