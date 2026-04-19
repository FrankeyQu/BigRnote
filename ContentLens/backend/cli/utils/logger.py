"""
日志工具
"""
import logging
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

def setup_logger(name: str = "contentlens", level: int = logging.INFO):
    """配置日志"""
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)]
    )
    return logging.getLogger(name)

logger = setup_logger()

def print_header(title: str):
    """打印标题"""
    console.print(f"\n[bold cyan]{'='*60}[/bold cyan]")
    console.print(f"[bold cyan]  {title}[/bold cyan]")
    console.print(f"[bold cyan]{'='*60}[/bold cyan]\n")

def print_success(message: str):
    """打印成功消息"""
    console.print(f"[bold green]✅ {message}[/bold green]")

def print_error(message: str):
    """打印错误消息"""
    console.print(f"[bold red]❌ {message}[/bold red]")

def print_warning(message: str):
    """打印警告消息"""
    console.print(f"[bold yellow]⚠️  {message}[/bold yellow]")

def print_info(message: str):
    """打印信息消息"""
    console.print(f"[bold blue]ℹ️  {message}[/bold blue]")

def print_progress():
    """创建进度条"""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    )
