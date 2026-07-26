"""
文件夹创建
- 批量创建文件夹
- 重名处理（跳过/覆盖/加后缀）
- 层级嵌套支持
- 取消支持
- 子文件夹模板
"""
import os
from typing import Callable, Optional
from .name_pipeline import NamePipeline


class FolderCreator:
    """文件夹创建器"""

    def __init__(self):
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def is_cancelled(self) -> bool:
        return self._cancelled

    @staticmethod
    def _make_unique_path(path: str, strategy: str = "suffix") -> str:
        """处理重名"""
        if not os.path.exists(path):
            return path

        if strategy == "overwrite":
            return path

        if strategy == "skip":
            return None  # 跳过

        # suffix: 自动加 (1)(2)(3)...
        base = path
        counter = 1
        while os.path.exists(path):
            path = f"{base} ({counter})"
            counter += 1
        return path

    def create_all(self, names: list[str], target_dir: str,
                   rename_strategy: str = "suffix",
                   on_progress: Callable = None,
                   subfolder_template: list[str] = None) -> dict:
        """
        批量创建文件夹

        :param names: 文件夹名称列表
        :param target_dir: 目标目录
        :param rename_strategy: 重名策略 suffix/skip/overwrite
        :param on_progress: 进度回调 (current, total, name, status, message)
        :param subfolder_template: 子文件夹模板列表
        :return: {"success": int, "skipped": int, "failed": int}
        """
        self._cancelled = False
        result = {"success": 0, "skipped": 0, "failed": 0}

        for i, name in enumerate(names):
            if self._cancelled:
                break

            folder_path = os.path.join(target_dir, name)

            try:
                # 处理重名
                if os.path.exists(folder_path):
                    if rename_strategy == "skip":
                        if on_progress:
                            on_progress(i + 1, len(names), name, "skipped", "已存在，跳过")
                        result["skipped"] += 1
                        continue

                    unique_path = self._make_unique_path(folder_path, rename_strategy)
                    if unique_path is None:
                        if on_progress:
                            on_progress(i + 1, len(names), name, "skipped", "已存在，跳过")
                        result["skipped"] += 1
                        continue
                    folder_path = unique_path

                # 创建目录
                os.makedirs(folder_path, exist_ok=True)

                # 创建子文件夹模板
                if subfolder_template:
                    for sub in subfolder_template:
                        sub_path = os.path.join(folder_path, sub)
                        os.makedirs(sub_path, exist_ok=True)

                if on_progress:
                    on_progress(i + 1, len(names), name, "success",
                                f"已创建{' + 子目录' if subfolder_template else ''}")
                result["success"] += 1

            except PermissionError:
                if on_progress:
                    on_progress(i + 1, len(names), name, "failed", "权限不足")
                result["failed"] += 1
            except OSError as e:
                if on_progress:
                    on_progress(i + 1, len(names), name, "failed", str(e))
                result["failed"] += 1

        return result
