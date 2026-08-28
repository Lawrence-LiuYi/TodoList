"""任务数据模型与 JSON 持久化（~/.todolist/data.json）。"""
import json
import os
import uuid
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime

from .config import DATA_FILE

_URGENCY = (0, 1, 2)


def _valid_date(s: str) -> bool:
    try:
        date.fromisoformat(s)
        return True
    except (ValueError, TypeError):
        return False


@dataclass
class Task:
    """单条任务。due/created 均为 ISO 格式字符串，便于直接序列化。"""

    title: str = ""
    done: bool = False
    urgency: int = 0          # 0 普通 / 1 较急 / 2 紧急
    due: str = ""             # "YYYY-MM-DD"
    created: str = ""
    id: str = ""

    @classmethod
    def new(cls, title: str, urgency: int = 0, due: date = None) -> "Task":
        return cls(
            title=title,
            urgency=urgency,
            due=(due or date.today()).isoformat(),
            created=datetime.now().isoformat(timespec="seconds"),
            id=uuid.uuid4().hex[:12],
        )

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        """容忍字段缺失/多余/非法值，尽量恢复数据。"""
        known = {f.name for f in fields(cls)}
        t = cls(**{k: v for k, v in d.items() if k in known})
        if not t.id:
            t.id = uuid.uuid4().hex[:12]
        if t.urgency not in _URGENCY:
            t.urgency = 0
        if not _valid_date(t.due):
            t.due = date.today().isoformat()
        return t


class Storage:
    """读写 data.json；写入采用临时文件 + 原子替换，避免写一半损坏。"""

    def __init__(self, path=DATA_FILE):
        self.path = path

    def load(self):
        """返回 (tasks, settings)；文件不存在或损坏时返回空数据。"""
        try:
            data = json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            return [], {}
        tasks = [Task.from_dict(d) for d in data.get("tasks", []) if isinstance(d, dict)]
        settings = data.get("settings") or {}
        return tasks, settings

    def save(self, tasks, settings: dict):
        data = {"tasks": [asdict(t) for t in tasks], "settings": settings}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
            os.replace(tmp, self.path)
        except OSError:
            pass  # 磁盘异常时静默失败，不打断交互
