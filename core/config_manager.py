"""
配置管理：读写 config.json，管理历史记录
"""
import json
import os
from datetime import datetime
from typing import Optional


DEFAULT_CONFIG = {
    "window_geometry": None,
    "last_target_dir": os.path.expanduser("~"),
    "subfolder_template": [],
    "rename_strategy": "suffix",  # suffix / skip / overwrite
    "enable_subfolder_template": False,
    "history": [],
    "max_history": 20,
}


class ConfigManager:
    """管理应用的持久化配置"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            # 默认在程序同级目录
            self.config_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "..", "config.json"
            )
        else:
            self.config_path = config_path
        self._config = dict(DEFAULT_CONFIG)
        self._load()

    def _load(self):
        """加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._config.update(data)
            except (json.JSONDecodeError, IOError):
                pass

    def save(self):
        """保存配置"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self._config, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default=None):
        return self._config.get(key, default)

    def set(self, key: str, value):
        self._config[key] = value

    def get_window_geometry(self):
        return self._config.get("window_geometry")

    def set_window_geometry(self, geometry: bytes):
        self._config["window_geometry"] = geometry.decode("latin-1") if isinstance(geometry, bytes) else geometry

    def get_last_target_dir(self) -> str:
        return self._config.get("last_target_dir", os.path.expanduser("~"))

    def set_last_target_dir(self, path: str):
        self._config["last_target_dir"] = path
        self.save()

    def get_history(self) -> list[dict]:
        return self._config.get("history", [])

    def add_history(self, names: list[str], target_dir: str,
                    created_count: int, skipped_count: int, failed_count: int):
        """添加一条历史记录"""
        history = self._config.get("history", [])
        entry = {
            "id": datetime.now().strftime("%Y%m%d_%H%M%S"),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "names": names,
            "target_dir": target_dir,
            "created_count": created_count,
            "skipped_count": skipped_count,
            "failed_count": failed_count,
        }
        history.insert(0, entry)
        max_history = self._config.get("max_history", 20)
        self._config["history"] = history[:max_history]
        self.save()

    def clear_history(self):
        self._config["history"] = []
        self.save()

    def get_subfolder_template(self) -> list[str]:
        return self._config.get("subfolder_template", [])

    def set_subfolder_template(self, template: list[str]):
        self._config["subfolder_template"] = template
        self.save()

    def get_rename_strategy(self) -> str:
        return self._config.get("rename_strategy", "suffix")

    def set_rename_strategy(self, strategy: str):
        self._config["rename_strategy"] = strategy
        self.save()
