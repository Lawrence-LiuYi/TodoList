"""全局常量与路径配置。"""
from pathlib import Path

APP_NAME = "TodoList"

DATA_DIR = Path.home() / ".todolist"
DATA_FILE = DATA_DIR / "data.json"

# 窗口
DEFAULT_SIZE = (320, 500)
MIN_SIZE = (300, 420)

# 贴边收起
SNAP_THRESHOLD = 10     # 距屏幕边缘 <= 10px 时自动贴边
SNAP_RELEASE = 30       # 展开状态下拖离边缘超过该距离才解除贴边
STRIP_WIDTH = 5         # 收起后露出的触发条宽度 (px)
EXPAND_DELAY = 1500     # 鼠标移出窗口后延迟收回 (ms)
ANIM_MS = 280           # 弹出/收起动画时长 (ms)
RESIZE_GRIP = 6         # 无边框窗口边缘缩放热区 (px)

# 紧迫程度 0/1/2
URGENCY_NAMES = ("普通", "较急", "紧急")
