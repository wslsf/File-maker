"""
名称处理流水线
- 去空格
- 过滤非法字符
- 去重
- 层级拆分（A/B/C → 生成完整路径列表）
"""
import re
from typing import Callable
from .sanitizer import sanitize, is_valid


class NamePipeline:
    """名称处理流水线，支持自定义 stage"""

    def __init__(self):
        self._stages: list[Callable] = []
        self._setup_default_stages()

    def _setup_default_stages(self):
        self._stages = [
            self._stage_strip,
            self._stage_sanitize,
            self._stage_remove_empty,
        ]

    @staticmethod
    def _stage_strip(names: list[str]) -> list[str]:
        return [n.strip() for n in names]

    @staticmethod
    def _stage_sanitize(names: list[str]) -> list[str]:
        return [sanitize(n) for n in names]

    @staticmethod
    def _stage_remove_empty(names: list[str]) -> list[str]:
        return [n for n in names if n]

    def process(self, names: list[str]) -> list[str]:
        """执行完整流水线"""
        result = list(names)
        for stage in self._stages:
            result = stage(result)
        return result

    def expand_hierarchy(self, names: list[str]) -> list[str]:
        """展开层级名称
        输入 'A/B/C' → 生成 ['A', 'A/B', 'A/B/C']
        """
        result = []
        for name in names:
            parts = name.replace("\\", "/").split("/")
            if len(parts) <= 1:
                result.append(name)
            else:
                path = ""
                for part in parts:
                    part = part.strip()
                    if not part:
                        continue
                    path = f"{path}/{part}" if path else part
                    result.append(path)
        return result

    @staticmethod
    def deduplicate(names: list[str]) -> list[str]:
        """去重并保留顺序"""
        seen = set()
        result = []
        for n in names:
            if n not in seen:
                seen.add(n)
                result.append(n)
        return result

    def process_full(self, names: list[str],
                     enable_hierarchy: bool = True) -> list[str]:
        """完整处理：清洗 → 去重 → 可选层级展开"""
        cleaned = self.process(names)
        if enable_hierarchy:
            cleaned = self.expand_hierarchy(cleaned)
        cleaned = self.deduplicate(cleaned)
        return cleaned
