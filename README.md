# TodoList — Windows 桌面贴边待办小工具

基于 **Python + PyQt6** 的轻量 Todo List，支持贴边自动收起、托盘常驻、全局热键、深浅主题与毛玻璃效果。数据保存在本地 JSON（`~/.todolist/data.json`），无需任何服务端。

![tech](https://img.shields.io/badge/Python-3.10+-blue) ![tech](https://img.shields.io/badge/Qt-PyQt6-green)

## 功能一览

| 分类 | 功能 |
| --- | --- |
| 任务管理 | 输入框回车/＋按钮添加；点击圆钮切换完成（✓ 弹跳反馈，完成后删除线+变淡）；悬停显示 ✕ 删除；右键菜单删除；按住行拖拽排序（带快照跟随与边缘自动滚动） |
| 贴边收起 | 窗口拖到屏幕左/右/顶边缘 ≤10px 自动收起，只露 5px 触发条；鼠标移入触发条 280ms 平滑滑入（ease-out），移出窗口 1.5s 后收回（ease-in） |
| 任务属性 | 截止日期（右键 → 修改截止日期，日历弹窗，默认今天）；紧迫程度 🟢普通 / 🟡较急 / 🔴紧急；双击标题行内编辑；逾期未完成显示红色「已逾期」 |
| 持久化 | 每次增删改自动原子写入 `~/.todolist/data.json`，启动自动恢复（含窗口位置/尺寸/贴边状态） |
| 加分项 | 托盘图标（显示/隐藏、主题、毛玻璃、置顶、自启、退出）；开机自启开关；无边框圆角半透明 + DWM 毛玻璃；顶部日期 + 平滑进度条 (3/7)；全局热键 Alt+T；深色/浅色主题 |

## 项目结构

```
TodoList/
├── main.py                    # 入口：应用初始化、装配主窗口/托盘/热键
├── requirements.txt
├── build.py                   # 一键打包脚本（PyInstaller + Qt 裁剪）
└── todolist/
    ├── config.py              # 常量：路径、贴边阈值、动画时长等
    ├── storage.py             # Task 数据类 + JSON 原子读写
    ├── theme.py               # 深/浅 QSS 主题与自绘调色板
    ├── blur.py                # Windows DWM 毛玻璃（失败自动降级）
    ├── hotkey.py              # 全局热键 RegisterHotKey（ctypes，零依赖）
    ├── autostart.py           # 开机自启（HKCU Run 注册表）
    ├── main_window.py         # 主窗口：贴边状态机、无边框拖拽/缩放
    ├── tray.py                # 托盘图标与菜单
    └── widgets/
        ├── common.py          # ElidedLabel（省略号文本）、Progressbar
        ├── header.py          # 标题栏：日期/进度/设置/隐藏，兼作拖拽区
        ├── task_item.py       # 任务行：状态圆钮、行内编辑、日期弹窗、右键菜单
        └── task_list.py       # 列表：增删动画、拖拽排序、自动滚动
```

## 本地运行

```bash
cd TodoList
pip install -r requirements.txt
python main.py
```

- 关闭窗口（— 按钮）= 隐藏到托盘，托盘右键「退出」才真正退出
- **Alt+T**：任意界面唤出 / 隐藏窗口
- 按住顶部标题栏拖动窗口；拖到屏幕边缘自动贴边收起；窗口四边可拖拽调整大小（最小 300×420）

## 打包

推荐目录版（启动快，体积小，经 Qt 裁剪后约 30~40 MB）：

```bash
pip install pyinstaller
python build.py          # 产物: dist/TodoList/TodoList.exe
```

单文件版（免安装单 exe，首次启动稍慢）：

```bash
pyinstaller --noconfirm --clean --onefile --windowed --name TodoList main.py
```

Nuitka（可选，编译型体积更小、启动更快）：

```bash
pip install nuitka
python -m nuitka --standalone --onefile --enable-plugin=pyqt6 ^
    --windows-disable-console --output-dir=dist --output-filename=TodoList.exe main.py
```

> 首次打包后如被杀毒软件误报，属于 PyInstaller 常见现象，加入信任即可。

## 数据与注册表

- 任务数据：`C:\Users\<你>\.todolist\data.json`（可随时备份/同步）
- 开机自启：`HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 下的 `PyTodoList` 项，取消勾选即自动删除

## 实现说明

- **贴边检测**：标题栏拖动时用 `moveEvent` 数据实时计算窗口与屏幕可用区（`QScreen.availableGeometry`）的距离，≤10px 触发 `QPropertyAnimation(geometry)` 收起；支持多显示器（按窗口所在屏幕计算）。
- **防回吸**：从贴边态拖出时需先离开 30px 释放区，才解除贴边/允许重新贴边，避免一拖就被吸回去。
- **毛玻璃**：`SetWindowCompositionAttribute`（ undocumented 但 Win10/11 稳定）开启 Blur Behind；失败或不支持时自动退化为纯半透明，功能不受影响。
- **无边框缩放**：通过应用级事件过滤器在 6px 边缘热区拦截鼠标，支持 8 方向缩放，光标形状自动切换。
