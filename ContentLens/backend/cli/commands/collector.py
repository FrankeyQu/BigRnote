"""
数据采集命令
"""
import click
import time
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.panel import Panel

from cli.services.justone_client import JustOneClient
from cli.services.db_manager import DatabaseManager
from cli.utils.logger import print_header, print_success, print_error, print_info, print_warning
from cli.utils.formatters import format_number, format_timedelta

console = Console()

# 品类定义
CATEGORIES = {
    '美妆': ['美妆', '护肤', '彩妆', '化妆技巧'],
    '时尚': ['穿搭', '时尚', '搭配', '衣服'],
    '美食': ['美食', '食谱', '烘焙', '探店'],
    '旅行': ['旅行', '旅游', '攻略', '打卡'],
    '家居': ['家居', '装修', '收纳', '布置'],
    '母婴': ['母婴', '育儿', '宝宝', '孕妇'],
    '健身': ['健身', '减肥', '运动', '瑜伽'],
    '数码': ['数码', '手机', '电脑', '测评'],
    '职场': ['职场', '工作', '求职', '面试'],
    '情感': ['情感', '恋爱', '婚姻', '心理'],
}

@click.group()
def collect():
    """数据采集命令"""
    pass

@collect.command()
def categories():
    """查看可采集的品类"""
    print_header("可采集的品类列表")

    table_data = []
    for category, keywords in CATEGORIES.items():
        table_data.append([category, ', '.join(keywords)])

    from rich.table import Table
    from rich import box

    table = Table(title="品类列表", box=box.ROUNDED)
    table.add_column("品类名称", style="cyan", width=12)
    table.add_column("搜索关键词", width=50)

    for row in table_data:
        table.add_row(*row)

    console.print(table)
    console.print(f"\n[dim]共 {len(CATEGORIES)} 个品类[/dim]")

@collect.command()
@click.option('--platform', '-p', type=click.Choice(['xhs', 'dy']), default='xhs', help='平台: xhs=小红书, dy=抖音')
@click.option('--category', '-c', help='品类名称')
@click.option('--keyword', '-k', help='自定义搜索关键词')
@click.option('--max-users', '-u', default=50, help='最多采集用户数')
@click.option('--max-notes', '-n', default=20, help='每个用户最多笔记数')
def category(platform, category, keyword, max_users, max_notes):
    """采集品类数据"""
    if not category and not keyword:
        print_error("请指定 --category 或 --keyword")
        return

    # 确定搜索关键词
    if keyword:
        keywords = [keyword]
    else:
        keywords = CATEGORIES.get(category, [category])

    print_header(f"开始采集品类数据")
    console.print(f"[cyan]平台:[/cyan] {platform.upper()}")
    console.print(f"[cyan]品类:[/cyan] {category or '自定义'}")
    console.print(f"[cyan]关键词:[/cyan] {', '.join(keywords)}")
    console.print(f"[cyan]最大用户数:[/cyan] {max_users}")
    console.print()

    start_time = time.time()
    stats = {
        'users_found': 0,
        'users_saved': 0,
        'notes_found': 0,
        'notes_saved': 0,
        'errors': 0
    }

    try:
        client = JustOneClient()

        # 搜索用户
        console.print("[bold yellow]🔍 搜索相关用户...[/bold yellow]")

        all_users = []
        for kw in keywords:
            console.print(f"[dim]搜索关键词: {kw}[/dim]")
            users = client.search_xiaohongshu_users(kw) if platform == 'xhs' else client.search_douyin_users(kw)

            for user in users[:max_users // len(keywords)]:
                if user not in all_users:
                    all_users.append(user)

            time.sleep(0.5)  # 避免请求过快

        stats['users_found'] = len(all_users)
        console.print(f"[green]找到 {len(all_users)} 个用户[/green]\n")

        if not all_users:
            print_warning("未找到相关用户")
            return

        # 采集用户笔记
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console
        ) as progress:

            user_task = progress.add_task("[cyan]采集用户资料...", total=len(all_users))
            notes_task = progress.add_task("[green]采集用户笔记...", total=len(all_users))

            for user in all_users:
                try:
                    # 获取用户资料
                    user_id = user.get('user_id') or user.get('id', '')
                    if not user_id:
                        progress.update(user_task, advance=1)
                        progress.update(notes_task, advance=1)
                        continue

                    # 保存用户
                    saved_id = client.save_account(platform, user)
                    if saved_id:
                        stats['users_saved'] += 1

                    progress.update(user_task, advance=1)

                    # 采集用户笔记
                    notes = []
                    if platform == 'xhs':
                        notes = client.get_xiaohongshu_user_notes(user_id, page_size=max_notes)
                    else:
                        notes = client.get_douyin_user_videos(user_id, page_size=max_notes)

                    stats['notes_found'] += len(notes)

                    if notes and saved_id:
                        saved_notes = client.save_notes(platform, saved_id, notes)
                        stats['notes_saved'] += saved_notes

                    progress.update(notes_task, advance=1)

                    time.sleep(0.3)  # 避免请求过快

                except Exception as e:
                    stats['errors'] += 1
                    console.print(f"[red]采集用户 {user.get('nickname', user_id)} 失败: {str(e)}[/red]")
                    progress.update(user_task, advance=1)
                    progress.update(notes_task, advance=1)

        elapsed = time.time() - start_time

        # 显示统计结果
        console.print()
        print_header("采集完成")

        console.print(Panel.fit(
            f"[bold]采集统计[/bold]\n"
            f"找到用户: {format_number(stats['users_found'])}\n"
            f"保存用户: {format_number(stats['users_saved'])}\n"
            f"找到笔记: {format_number(stats['notes_found'])}\n"
            f"保存笔记: {format_number(stats['notes_saved'])}\n"
            f"错误数: {format_number(stats['errors'])}\n"
            f"耗时: {format_timedelta(elapsed)}",
            title="📊 采集结果",
            border_style="green"
        ))

        client.close()

    except Exception as e:
        print_error(f"采集失败: {str(e)}")
        import traceback
        console.print(f"[red]{traceback.format_exc()}[/red]")

@collect.command()
@click.option('--platform', '-p', type=click.Choice(['xhs', 'dy']), default='xhs', help='平台')
@click.option('--user-id', '-u', required=True, help='用户ID')
@click.option('--max-notes', '-n', default=50, help='最大笔记数')
def user(platform, user_id, max_notes):
    """采集指定用户数据"""
    print_header(f"采集用户数据")
    console.print(f"[cyan]平台:[/cyan] {platform.upper()}")
    console.print(f"[cyan]用户ID:[/cyan] {user_id}")
    console.print(f"[cyan]最大笔记数:[/cyan] {max_notes}")
    console.print()

    start_time = time.time()
    stats = {'notes_saved': 0, 'errors': 0}

    try:
        client = JustOneClient()

        # 获取用户资料
        console.print("[yellow]获取用户资料...[/yellow]")
        if platform == 'xhs':
            profile = client.get_xiaohongshu_user_profile(user_id)
        else:
            profile = client.get_douyin_user_profile(user_id)

        if not profile:
            print_error("获取用户资料失败")
            return

        console.print(f"[green]✓ 用户名: {profile.get('nickname', '未知')}[/green]")
        console.print(f"[green]✓ 粉丝数: {format_number(profile.get('followers_count', 0))}[/green]")

        # 保存用户
        account_id = client.save_account(platform, profile)
        if not account_id:
            print_error("保存用户失败")
            return

        print_success(f"用户资料已保存 (ID: {account_id})")

        # 采集笔记
        console.print("\n[yellow]采集用户笔记...[/yellow]")

        notes = []
        page = 1
        while len(notes) < max_notes:
            if platform == 'xhs':
                batch = client.get_xiaohongshu_user_notes(user_id, page=page, page_size=20)
            else:
                batch = client.get_douyin_user_videos(user_id, page=page, page_size=20)

            if not batch:
                break

            notes.extend(batch)
            page += 1

            if len(batch) < 20:
                break

            time.sleep(0.5)

        notes = notes[:max_notes]
        console.print(f"[green]找到 {len(notes)} 篇笔记[/green]")

        if notes:
            stats['notes_saved'] = client.save_notes(platform, account_id, notes)
            print_success(f"保存了 {stats['notes_saved']} 篇笔记")

        elapsed = time.time() - start_time

        console.print()
        console.print(Panel.fit(
            f"[bold]采集完成[/bold]\n"
            f"保存笔记: {format_number(stats['notes_saved'])}\n"
            f"耗时: {format_timedelta(elapsed)}",
            title="✅ 结果",
            border_style="green"
        ))

        client.close()

    except Exception as e:
        print_error(f"采集失败: {str(e)}")
        import traceback
        console.print(f"[red]{traceback.format_exc()}[/red]")

@collect.command()
@click.option('--platform', '-p', type=click.Choice(['xhs', 'dy']), default='xhs', help='平台')
@click.option('--keyword', '-k', required=True, help='搜索关键词')
@click.option('--max-notes', '-n', default=100, help='最大笔记数')
def search(platform, keyword, max_notes):
    """搜索并采集笔记"""
    print_header(f"搜索笔记")
    console.print(f"[cyan]平台:[/cyan] {platform.upper()}")
    console.print(f"[cyan]关键词:[/cyan] {keyword}")
    console.print(f"[cyan]最大笔记数:[/cyan] {max_notes}")
    console.print()

    start_time = time.time()
    stats = {'notes_found': 0, 'notes_saved': 0, 'errors': 0}

    try:
        client = JustOneClient()

        # 搜索笔记
        console.print("[yellow]搜索笔记...[/yellow]")

        all_notes = []
        page = 1
        while len(all_notes) < max_notes:
            if platform == 'xhs':
                batch = client.search_xiaohongshu_notes(keyword, page=page, page_size=20)
            else:
                batch = client.search_douyin_videos(keyword, page=page, page_size=20)

            if not batch:
                break

            all_notes.extend(batch)
            page += 1

            if len(batch) < 20:
                break

            time.sleep(0.5)

        all_notes = all_notes[:max_notes]
        stats['notes_found'] = len(all_notes)

        console.print(f"[green]找到 {len(all_notes)} 篇笔记[/green]")

        if not all_notes:
            print_warning("未找到相关笔记")
            return

        # 提取作者并保存
        console.print("\n[yellow]提取作者信息...[/yellow]")

        from collections import defaultdict
        author_notes = defaultdict(list)

        for note in all_notes:
            author_id = note.get('user_id') or note.get('author', {}).get('user_id', '')
            if author_id:
                author_notes[author_id].append(note)

        console.print(f"[green]找到 {len(author_notes)} 个作者[/green]")

        # 保存作者和笔记
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]保存数据...", total=len(author_notes))

            for author_id, notes in author_notes.items():
                try:
                    # 获取作者资料
                    if platform == 'xhs':
                        profile = client.get_xiaohongshu_user_profile(author_id)
                    else:
                        profile = client.get_douyin_user_profile(author_id)

                    if profile:
                        account_id = client.save_account(platform, profile)
                        if account_id:
                            saved = client.save_notes(platform, account_id, notes)
                            stats['notes_saved'] += saved

                    progress.update(task, advance=1)
                    time.sleep(0.3)

                except Exception as e:
                    stats['errors'] += 1
                    progress.update(task, advance=1)

        elapsed = time.time() - start_time

        console.print()
        console.print(Panel.fit(
            f"[bold]搜索完成[/bold]\n"
            f"找到笔记: {format_number(stats['notes_found'])}\n"
            f"保存笔记: {format_number(stats['notes_saved'])}\n"
            f"作者数: {format_number(len(author_notes))}\n"
            f"耗时: {format_timedelta(elapsed)}",
            title="✅ 结果",
            border_style="green"
        ))

        client.close()

    except Exception as e:
        print_error(f"搜索失败: {str(e)}")
        import traceback
        console.print(f"[red]{traceback.format_exc()}[/red]")

@collect.command()
@click.option('--user-id', '-u', help='指定用户ID')
def test(user_id):
    """测试API连接"""
    print_header("测试 Just One API 连接")

    try:
        client = JustOneClient()
        console.print("[green]✓ API客户端初始化成功[/green]")
        console.print(f"[cyan]API地址:[/cyan] {client.base_url}")

        if user_id:
            console.print(f"\n[yellow]测试获取用户资料: {user_id}[/yellow]")
            profile = client.get_xiaohongshu_user_profile(user_id)

            if profile:
                console.print("[green]✓ 获取用户资料成功[/green]")
                console.print(f"[cyan]用户名:[/cyan] {profile.get('nickname', '未知')}")
                console.print(f"[cyan]粉丝数:[/cyan] {format_number(profile.get('followers_count', 0))}")
            else:
                print_warning("获取用户资料返回空")

        else:
            # 通用测试
            console.print("\n[yellow]测试笔记搜索...[/yellow]")
            notes = client.search_xiaohongshu_notes("美食", page_size=5)

            if notes:
                console.print(f"[green]✓ 搜索成功，找到 {len(notes)} 条笔记[/green]")
            else:
                print_warning("搜索返回空结果")

        client.close()
        print_success("API连接测试完成")

    except Exception as e:
        print_error(f"API连接失败: {str(e)}")
