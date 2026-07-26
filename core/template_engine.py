"""
批量编号模板引擎
- {01~10} → 01, 02, 03...10
- {1~5} → 1, 2, 3, 4, 5
- {A,B,C} → A, B, C
- 支持组合：客户{1~5}_{A,B} → 客户1_A, 客户1_B...
"""
import re
from itertools import product


class TemplateEngine:
    """模板引擎"""

    # 匹配数字范围模板 {1~10} {01~10}
    RE_RANGE = re.compile(r"\{(\d+)~(\d+)\}")
    # 匹配花括号内的任意内容（先处理范围，再处理枚举）
    RE_BRACES = re.compile(r"\{([^}]+)\}")

    def expand(self, text: str) -> list[str]:
        """展开单个模板字符串，返回展开后的名称列表"""
        results = [text]
        results = self._expand_ranges(results)
        results = self._expand_enums(results)
        return results

    def expand_many(self, texts: list[str]) -> list[str]:
        """批量展开"""
        results = []
        for text in texts:
            results.extend(self.expand(text))
        return results

    @staticmethod
    def _expand_ranges(texts: list[str]) -> list[str]:
        """展开数字范围 {01~10} {1~5}"""
        results = []
        for text in texts:
            matches = list(TemplateEngine.RE_RANGE.finditer(text))
            if not matches:
                results.append(text)
                continue

            # 生成所有组合
            parts = []
            last_end = 0
            ranges = []

            for m in matches:
                start_str = m.group(1)  # 起始数字（可能带前导零）
                start = int(start_str)
                end = int(m.group(2))
                parts.append(text[last_end:m.start()])
                # 若起始数字以 '0' 开头则按此宽度补零
                width = len(start_str) if start_str.startswith("0") else 0
                ranges.append((start, end, width))
                last_end = m.end()

            parts.append(text[last_end:])

            # 笛卡尔积展开
            range_values = []
            for start, end, width in ranges:
                if width > 0:
                    values = [str(i).zfill(width) for i in range(start, end + 1)]
                else:
                    values = [str(i) for i in range(start, end + 1)]
                range_values.append(values)

            for combo in product(*range_values):
                result = ""
                for i, part in enumerate(parts[:-1]):
                    result += part + combo[i]
                result += parts[-1]
                results.append(result)

        return results

    @staticmethod
    def _expand_enums(texts: list[str]) -> list[str]:
        """展开枚举 {A,B,C}"""
        results = []
        for text in texts:
            matches = list(TemplateEngine.RE_BRACES.finditer(text))
            if not matches:
                results.append(text)
                continue

            parts = []
            last_end = 0
            enum_values = []

            for m in matches:
                inner = m.group(1)
                # 数字范围已由 _expand_ranges 处理，跳过纯数字范围
                if re.match(r"^\d+~\d+$", inner):
                    parts.append(text[last_end:m.end()])
                    enum_values.append([text[m.start():m.end()]])
                    last_end = m.end()
                    continue

                # 拆分为枚举项
                items = [item.strip() for item in inner.split(",")]
                if len(items) >= 2:
                    parts.append(text[last_end:m.start()])
                    enum_values.append(items)
                    last_end = m.end()
                else:
                    # 不是可展开的枚举，保留原样
                    parts.append(text[last_end:m.end()])
                    enum_values.append([text[m.start():m.end()]])
                    last_end = m.end()

            parts.append(text[last_end:])

            for combo in product(*enum_values):
                result = ""
                for i, part in enumerate(parts[:-1]):
                    result += part + combo[i]
                result += parts[-1]
                results.append(result)

        return results
