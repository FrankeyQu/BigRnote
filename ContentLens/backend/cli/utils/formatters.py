"""
格式化工具
"""
from datetime import datetime
from typing import Any, Dict, List

def format_number(num: int) -> str:
    """格式化数字，添加千分位"""
    return f"{num:,}"

def format_size(size_bytes: int) -> str:
    """格式化字节大小"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"

def format_datetime(dt: datetime) -> str:
    """格式化日期时间"""
    return dt.strftime("%Y-%m-%d %H:%M:%S")

def format_timedelta(seconds: float) -> str:
    """格式化时间差"""
    if seconds < 60:
        return f"{seconds:.1f}秒"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}分钟"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}小时"

def format_table(headers: List[str], rows: List[List[Any]], max_width: int = 80) -> str:
    """格式化表格"""
    from rich.table import Table
    from rich.console import Console
    from io import StringIO

    table = Table(show_header=True, header_style="bold magenta")

    for header in headers:
        table.add_column(header)

    for row in rows:
        table.add_row(*[str(cell) for cell in row])

    console = Console(file=StringIO(), width=max_width)
    console.print(table)
    return console.file.getvalue()

def format_dict(data: Dict[str, Any], indent: int = 0) -> str:
    """格式化字典为可读字符串"""
    lines = []
    prefix = "  " * indent

    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            lines.append(format_dict(value, indent + 1))
        elif isinstance(value, list):
            lines.append(f"{prefix}{key}: [{len(value)} items]")
        else:
            lines.append(f"{prefix}{key}: {value}")

    return "\n".join(lines)

def format_stats_table(stats: Dict[str, Any]) -> str:
    """格式化统计信息表格"""
    from rich.table import Table
    from rich.console import Console
    from io import StringIO

    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold cyan", width=20)
    table.add_column(style="white", width=30)

    for key, value in stats.items():
        table.add_row(f"{key}:", str(value))

    console = Console(file=StringIO())
    console.print(table)
    return console.file.getvalue()
