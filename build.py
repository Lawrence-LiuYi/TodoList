"""一键打包：PyInstaller(onedir) + Qt 冗余组件裁剪，显著减小体积。

用法:
    pip install pyinstaller
    python build.py

产物: dist/TodoList/TodoList.exe（绿色目录版，启动速度快）
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "TodoList"

# 本工具只用到 QtCore / QtGui / QtWidgets，其余 Qt DLL 一律删除
KEEP_DLLS = {"qt6core.dll", "qt6gui.dll", "qt6widgets.dll"}
PRUNE_PLUGIN_DIRS = ("imageformats", "iconengines", "multimedia",
                     "sensors", "sensorsplugins", "webview", "networkinformation")


def main():
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
         "--onedir", "--windowed", "--name", NAME, str(ROOT / "main.py")],
        check=True, cwd=ROOT,
    )

    base = ROOT / "dist" / NAME
    internal = base / "_internal"
    qt_root = internal / "PyQt6" / "Qt6"
    qt_bin = qt_root / "bin"
    plugins = qt_root / "plugins"

    if qt_bin.is_dir():
        for f in qt_bin.glob("*.dll"):
            if f.name.lower() not in KEEP_DLLS:
                f.unlink(missing_ok=True)
    if plugins.is_dir():
        for d in PRUNE_PLUGIN_DIRS:
            shutil.rmtree(plugins / d, ignore_errors=True)
    shutil.rmtree(qt_root / "translations", ignore_errors=True)

    size = sum(f.stat().st_size for f in base.rglob("*") if f.is_file())
    print(f"\n打包完成: {base}")
    print(f"体积: {size / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
