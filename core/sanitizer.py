"""
Windows 文件名合法性检查与清理工具
"""
import re
import unicodedata

# Windows 文件名非法字符
ILLEGAL_CHARS = r'[\\/:*?"<>|]'
# Windows 保留名称
RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}
# 最大路径长度（不含驱动器号和冒号）
MAX_PATH = 240


def sanitize(name: str) -> str:
    """清理单个名称，返回清洗后的结果"""
    if not name or not name.strip():
        return ""

    s = name.strip()
    # 替换非法字符为空格
    s = re.sub(ILLEGAL_CHARS, " ", s)
    # 压缩多个空格为一个
    s = re.sub(r"\s+", " ", s)
    # 去除首尾空格和点
    s = s.strip().strip(".")
    # 处理保留名称
    base = s.split(".")[0].upper()
    if base in RESERVED_NAMES:
        s = f"_{s}"
    # 截断过长名称
    if len(s) > MAX_PATH:
        s = s[:MAX_PATH].rstrip()
    return s


def is_valid(name: str) -> tuple[bool, str]:
    """检查名称是否合法，返回 (是否合法, 原因)"""
    if not name or not name.strip():
        return False, "名称为空"
    if re.search(ILLEGAL_CHARS, name):
        return False, f"包含非法字符: {re.findall(ILLEGAL_CHARS, name)}"
    if name.strip() in (".", ".."):
        return False, "不能是 . 或 .."
    base = name.strip().split(".")[0].upper()
    if base in RESERVED_NAMES:
        return False, f"是 Windows 保留名称: {base}"
    if len(name) > MAX_PATH:
        return False, f"名称过长 ({len(name)} > {MAX_PATH})"
    return True, ""
