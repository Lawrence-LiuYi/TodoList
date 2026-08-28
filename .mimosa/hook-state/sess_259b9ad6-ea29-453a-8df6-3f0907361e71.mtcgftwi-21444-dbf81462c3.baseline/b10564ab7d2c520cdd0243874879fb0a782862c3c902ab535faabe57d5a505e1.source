"""TodoList 入口：初始化应用、主题、主窗口、托盘与全局热键。"""
import sys

from PyQt6.QtWidgets import QApplication

from todolist import theme
from todolist.storage import Storage
from todolist.hotkey import GlobalHotkey
from todolist.main_window import MainWindow
from todolist.tray import TrayController, make_icon


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("TodoList")
    app.setApplicationDisplayName("TodoList")
    app.setWindowIcon(make_icon())
    app.setQuitOnLastWindowClosed(False)   # 关闭/隐藏窗口不退出，常驻托盘

    storage = Storage()
    tasks, settings = storage.load()       # 启动时自动加载上次数据
    theme.apply_theme(app, settings.get("theme", "light"))

    win = MainWindow(storage, tasks, settings)
    tray = TrayController(win)

    hotkey = GlobalHotkey("Alt+T", win.toggle_from_hotkey)
    if not hotkey.start():
        tray.notify("TodoList", "全局热键 Alt+T 注册失败，可能被其他程序占用")

    app.aboutToQuit.connect(win.save_on_quit)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
