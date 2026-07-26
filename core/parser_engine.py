"""
统一解析引擎
- 自动识别 TXT / CSV / TSV / Excel
- 返回统一格式：list[dict] （每行一个 dict）
- 建议提取的列名
"""
import os
import csv


class ParserEngine:
    """解析引擎"""

    @staticmethod
    def detect_format(file_path: str) -> str:
        """检测文件格式"""
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".txt":
            return "txt"
        elif ext in (".csv", ".tsv"):
            return "csv"
        elif ext in (".xlsx", ".xls"):
            return "excel"
        return "unknown"

    @staticmethod
    def parse(file_path: str) -> tuple[list[dict], str]:
        """
        解析文件，返回 (数据, 建议列名)

        返回的数据格式：
        - TXT: [{"内容": "名称1"}, {"内容": "名称2"}, ...]
        - CSV/TSV: [{"列名1": "值1", "列名2": "值2"}, ...]
        - Excel: [{"列名1": "值1", "列名2": "值2"}, ...]
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        fmt = ParserEngine.detect_format(file_path)
        suggested_col = ""

        if fmt == "txt":
            return ParserEngine._parse_txt(file_path)
        elif fmt == "csv":
            return ParserEngine._parse_csv(file_path)
        elif fmt == "excel":
            return ParserEngine._parse_excel(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_path}")

    @staticmethod
    def _parse_txt(file_path: str) -> tuple[list[dict], str]:
        """解析纯文本文件"""
        with open(file_path, "r", encoding="utf-8-sig") as f:
            lines = f.readlines()
        data = [{"内容": line.rstrip("\n\r")} for line in lines]
        return data, "内容"

    @staticmethod
    def _parse_csv(file_path: str) -> tuple[list[dict], str]:
        """解析 CSV/TSV 文件（自动检测分隔符）"""
        with open(file_path, "r", encoding="utf-8-sig", newline="") as f:
            first_line = f.readline()
            f.seek(0)

            # 自动检测分隔符
            if "\t" in first_line:
                sep = "\t"
            elif ";" in first_line.rstrip():
                sep = ";"
            else:
                sep = ","

            reader = csv.DictReader(f, delimiter=sep)
            data = []
            for row in reader:
                # 去除键和值的首尾空白
                cleaned = {}
                for k, v in row.items():
                    key = k.strip() if k else k
                    cleaned[key] = v.strip() if v else ""
                if any(cleaned.values()):  # 跳过全空行
                    data.append(cleaned)

            suggested_col = reader.fieldnames[0].strip() if reader.fieldnames else ""
            return data, suggested_col

    @staticmethod
    def _parse_excel(file_path: str) -> tuple[list[dict], str]:
        """解析 Excel 文件（使用 openpyxl）"""
        from openpyxl import load_workbook

        wb = load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active

        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            wb.close()
            return [], ""

        # 第一行为表头
        headers = [str(h).strip() if h is not None else "" for h in rows[0]]
        # 如果没有有效表头，用 列A, 列B... 代替
        if not any(headers):
            headers = [f"列{chr(65+i)}" for i in range(len(headers))]

        data = []
        for row in rows[1:]:
            row_data = {}
            has_value = False
            for i, val in enumerate(row):
                key = headers[i] if i < len(headers) else f"列{i+1}"
                str_val = str(val).strip() if val is not None else ""
                row_data[key] = str_val
                if str_val:
                    has_value = True
            if has_value:
                data.append(row_data)

        wb.close()
        suggested_col = headers[0] if headers else ""
        return data, suggested_col
