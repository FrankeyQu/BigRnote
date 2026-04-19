"""
数据库管理命令
"""
import click
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from cli.services.db_manager import DatabaseManager
from cli.utils.logger import print_header, print_success, print_error, print_info
from cli.utils.formatters import format_number, format_size, format_datetime

console = Console()

@click.group()
def database():
    """数据库管理命令"""
    pass

@database.command()
@click.option('--platform', '-p', help='指定平台: xhs, dy')
def stats(platform):
    """查看数据库统计信息"""
    print_header("ContentLens 数据库统计")

    db = DatabaseManager()

    # 概览统计
    overview = db.get_overview_stats()

    console.print(Panel.fit(
        f"[bold]总览[/bold]\n"
        f"账号总数: [cyan]{format_number(overview['total_accounts'])}[/cyan]\n"
        f"笔记总数: [cyan]{format_number(overview['total_notes'])}[/cyan]\n"
        f"用户总数: [cyan]{format_number(overview['total_users'])}[/cyan]\n"
        f"诊断总数: [cyan]{format_number(overview['total_diagnoses'])}[/cyan]\n"
        f"追踪账号: [cyan]{format_number(overview['tracked_accounts'])}[/cyan]",
        title="📊 数据概览",
        border_style="cyan"
    ))

    # 今日新增
    console.print(Panel.fit(
        f"[bold]今日新增[/bold]\n"
        f"新增账号: [green]+{format_number(overview['today_new_accounts'])}[/green]\n"
        f"新增笔记: [green]+{format_number(overview['today_new_notes'])}[/green]",
        title="📈 今日动态",
        border_style="green"
    ))

    # 平台分布
    platform_stats = db.get_platform_stats(platform)

    if platform:
        # 单个平台统计
        console.print(Panel.fit(
            f"[bold]平台: {platform}[/bold]\n"
            f"账号数: {format_number(platform_stats['account_count'])}\n"
            f"笔记数: {format_number(platform_stats['note_count'])}\n"
            f"总点赞: {format_number(platform_stats['total_likes'])}\n"
            f"总评论: {format_number(platform_stats['total_comments'])}\n"
            f"总收藏: {format_number(platform_stats['total_collects'])}",
            title=f"📱 {platform.upper()} 统计",
            border_style="magenta"
        ))
    else:
        # 所有平台统计
        table = Table(title="📱 平台分布", box=box.ROUNDED)
        table.add_column("平台", style="cyan", width=15)
        table.add_column("账号数", style="green", justify="right")
        table.add_column("笔记数", style="yellow", justify="right")

        for p in platform_stats.get('platforms', []):
            table.add_row(
                p['platform'].upper(),
                format_number(p['account_count']),
                format_number(p['note_count'])
            )

        console.print(table)

    # 数据库大小
    db_size = db.get_database_size()
    console.print(f"\n[dim]数据库大小: {db_size['size']}[/dim]")

@database.command()
@click.option('--limit', '-l', default=50, help='显示记录数')
@click.option('--platform', '-p', help='指定平台')
def history(limit, platform):
    """查看采集历史"""
    print_header("采集历史记录")

    db = DatabaseManager()
    history = db.get_collection_history(limit=limit, platform=platform)

    if not history:
        print_info("暂无采集记录")
        return

    table = Table(title=f"最近 {len(history)} 条采集记录", box=box.ROUNDED)
    table.add_column("ID", style="dim", width=6)
    table.add_column("标题", width=30)
    table.add_column("作者", style="cyan", width=15)
    table.add_column("平台", width=8)
    table.add_column("点赞", justify="right", width=8)
    table.add_column("收藏时间", width=18)

    for record in history:
        table.add_row(
            str(record['id']),
            record['title'] or '无标题',
            record['author'] or '未知',
            record['platform'].upper(),
            format_number(record['likes']) if record['likes'] else '0',
            format_datetime(record['collected_at']) if record['collected_at'] else '-'
        )

    console.print(table)

@database.command()
def tables():
    """查看所有数据表"""
    print_header("数据库表列表")

    db = DatabaseManager()
    tables_info = db.get_table_info()

    table = Table(title=f"共 {len(tables_info)} 张表", box=box.ROUNDED)
    table.add_column("表名", style="cyan", width=25)
    table.add_column("记录数", justify="right", width=12)
    table.add_column("最后更新", width=20)

    for t in tables_info:
        last_update = format_datetime(t['last_update']) if t['last_update'] else '-'
        table.add_row(
            t['table_name'],
            format_number(t['row_count']),
            last_update
        )

    console.print(table)

@database.command()
@click.option('--platform', '-p', help='指定平台')
@click.option('--limit', '-l', default=20, help='显示数量')
def top(platform, limit):
    """查看热门帖子"""
    print_header("热门帖子排行")

    db = DatabaseManager()
    posts = db.get_top_posts(platform=platform, limit=limit)

    if not posts:
        print_info("暂无数据")
        return

    table = Table(title=f"点赞数最高的 {len(posts)} 篇帖子", box=box.ROUNDED)
    table.add_column("排名", justify="center", width=6)
    table.add_column("标题", width=35)
    table.add_column("作者", style="cyan", width=15)
    table.add_column("平台", width=8)
    table.add_column("点赞", style="red", justify="right", width=10)
    table.add_column("评论", style="blue", justify="right", width=8)

    for i, post in enumerate(posts, 1):
        table.add_row(
            f"#{i}",
            post['title'] or '无标题',
            post['author'] or '未知',
            post['platform'].upper(),
            format_number(post['likes']) if post['likes'] else '0',
            format_number(post['comments']) if post['comments'] else '0'
        )

    console.print(table)

@database.command()
def categories():
    """查看品类统计"""
    print_header("品类统计")

    db = DatabaseManager()
    stats = db.get_category_stats()

    if not stats:
        print_info("暂无品类数据")
        return

    table = Table(title=f"共 {len(stats)} 个品类", box=box.ROUNDED)
    table.add_column("品类", style="cyan", width=20)
    table.add_column("笔记数", justify="right", width=12)
    table.add_column("平均点赞", justify="right", width=12)
    table.add_column("总点赞", justify="right", width=12)

    for s in stats:
        table.add_row(
            s['category'],
            format_number(s['note_count']),
            format_number(int(s['avg_likes'])),
            format_number(s['total_likes'])
        )

    console.print(table)

@database.command()
@click.argument('table_name')
@click.option('--format', '-f', type=click.Choice(['csv', 'json']), default='csv', help='导出格式')
@click.option('--output', '-o', default='./exports', help='输出目录')
@click.option('--limit', '-l', default=10000, help='最大导出条数')
def export(table_name, format, output, limit):
    """导出表数据"""
    print_header(f"导出表: {table_name}")

    db = DatabaseManager()

    # 创建输出目录
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)

    try:
        if format == 'csv':
            file_path = db.export_table_to_csv(table_name, str(output_path), limit)
        else:
            file_path = db.export_table_to_json(table_name, str(output_path), limit)

        print_success(f"导出成功: {file_path}")
    except Exception as e:
        print_error(f"导出失败: {str(e)}")

@database.command()
@click.option('--days', '-d', default=30, help='天数')
def volume(days):
    """查看数据量趋势"""
    print_header(f"最近 {days} 天数据量趋势")

    db = DatabaseManager()
    volumes = db.get_data_volume_by_date(days=days)

    if not volumes:
        print_info("暂无数据")
        return

    table = Table(title=f"每日新增笔记数", box=box.ROUNDED)
    table.add_column("日期", style="cyan", width=15)
    table.add_column("笔记数", justify="right", width=12)
    table.add_column("趋势", width=30)

    for v in volumes:
        bar_length = min(int(v['note_count'] / 10), 30)
        bar = "█" * bar_length
        table.add_row(
            str(v['date']),
            format_number(v['note_count']),
            f"[cyan]{bar}[/cyan]"
        )

    console.print(table)
