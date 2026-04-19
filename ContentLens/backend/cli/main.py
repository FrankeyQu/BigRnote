"""
ContentLens CLI - 主入口文件
后台管理和数据采集命令行工具
"""
import click
from rich.console import Console

from cli.commands.database import database
from cli.commands.collector import collect
from cli.utils.logger import print_header, print_success

console = Console()

@click.group()
@click.version_option(version="1.0.0", prog_name="contentlens")
def cli():
    """
    ContentLens - 内容分析平台后台管理工具

    支持功能:
    • 数据库管理和统计
    • 数据采集（小红书、抖音）
    • 品类数据采集
    • 账号数据采集
    • 数据导出
    """
    pass

# 注册命令组
cli.add_command(database)
cli.add_command(collect)

# 数据库管理命令
@cli.command()
def status():
    """快速查看系统状态"""
    from cli.services.db_manager import DatabaseManager

    print_header("ContentLens 系统状态")

    try:
        db = DatabaseManager()
        stats = db.get_overview_stats()
        db_size = db.get_database_size()

        from rich.table import Table
        from rich import box

        table = Table(box=box.ROUNDED)
        table.add_column("项目", style="cyan", width=25)
        table.add_column("数值", justify="right", width=15)

        table.add_row("账号总数", f"{stats.get('total_accounts', 0):,}")
        table.add_row("笔记总数", f"{stats.get('total_notes', 0):,}")
        table.add_row("用户总数", f"{stats.get('total_users', 0):,}")
        table.add_row("诊断总数", f"{stats.get('total_diagnoses', 0):,}")
        table.add_row("追踪账号", f"{stats.get('tracked_accounts', 0):,}")
        table.add_row("数据库大小", db_size.get('size', 'N/A'))

        console.print(table)

    except Exception as e:
        console.print(f"[red]获取状态失败: {str(e)}[/red]")

@cli.command()
def info():
    """查看系统信息"""
    print_header("ContentLens 系统信息")

    from rich.panel import Panel

    info_text = """
[bold cyan]项目信息[/bold cyan]
  版本: 2.0.0
  名称: ContentLens

[bold cyan]技术栈[/bold cyan]
  前端: Next.js 14
  后端: FastAPI
  数据库: PostgreSQL 16
  缓存: Redis 7
  AI引擎: MiniMax M2.7

[bold cyan]使用帮助[/bold cyan]
  数据库管理:
    python -m cli database --help

  数据采集:
    python -m cli collect --help

  快速查看状态:
    python -m cli status

[bold cyan]文档[/bold cyan]
  API文档: http://82.156.43.48:8000/docs
  前端: http://82.156.43.48
    """

    console.print(Panel.fit(info_text, title="📖 系统信息", border_style="cyan"))

if __name__ == '__main__':
    cli()
