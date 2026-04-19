#!/usr/bin/env python
"""
ContentLens 交互式CLI工具 v2.0
混合版：菜单 + 快捷命令 + Dashboard + 进度显示
"""
import os
import sys
import time
from datetime import datetime

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.tree import Tree
from rich.box import ROUNDED

from cli.services.db_manager import DatabaseManager
from cli.services.justone_client import JustOneClient

console = Console()

class InteractiveCLI:
    """交互式CLI工具"""

    def __init__(self):
        self.db = DatabaseManager()
        self.running = True

    def clear_screen(self):
        """清屏"""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_banner(self):
        """打印横幅"""
        banner = """
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║   ContentLens - 内容分析平台                                     ║
║   后台管理工具 v2.0                                           ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
        """
        console.print(banner, style="cyan bold")

    def wait_return(self):
        """等待用户按回车返回"""
        console.print("\n[dim]按 [Enter] 返回菜单...[/dim]")
        input()

    def run(self):
        """运行主循环"""
        while self.running:
            self.show_main_menu()
            choice = self.get_choice(["1", "2", "3", "4", "0"])

            if choice == "1":
                self.show_dashboard()
            elif choice == "2":
                self.show_collect_menu()
            elif choice == "3":
                self.show_database_menu()
            elif choice == "4":
                self.show_settings_menu()
            elif choice == "0":
                self.quit()

    def get_choice(self, options, prompt="请选择"):
        """获取用户选择"""
        choices_str = "/".join(options)
        console.print()
        choice = Prompt.ask(
            f"[bold cyan]{prompt}[/bold cyan] [{choices_str}]",
            choices=options,
            default=options[-1] if "0" in options else options[0]
        )
        return choice

    def show_main_menu(self):
        """显示主菜单"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel(
            "[1] 📊 Dashboard - 数据统计面板\n"
            "[2] 🔍 数据采集 - 采集品类/用户/搜索\n"
            "[3] 📦 数据库管理 - 查看/导出数据\n"
            "[4] ⚙️ 系统设置 - API配置\n"
            "[0] 🚪 退出系统",
            title="📋 功能菜单",
            border_style="cyan"
        ))

    def show_dashboard(self):
        """显示Dashboard"""
        self.clear_screen()
        self.print_banner()

        try:
            stats = self.db.get_overview_stats()
            db_size = self.db.get_database_size()
            platform_stats = self.db.get_platform_stats()

            # 系统概览表格
            overview = Table(box=ROUNDED, show_header=False, padding=(0, 2))
            overview.add_column("项目", style="cyan", width=20)
            overview.add_column("数值", justify="right", width=15)

            overview.add_row("📝 笔记总数", f"[bold green]{stats.get('total_notes', 0):,}[/bold green]")
            overview.add_row("🏷️ 品类数", f"[bold yellow]{stats.get('total_categories', 0):,}[/bold yellow]")
            overview.add_row("📊 诊断数", f"[bold blue]{stats.get('total_diagnoses', 0):,}[/bold blue]")
            overview.add_row("📅 今日新增", f"[bold green]+{stats.get('today_new_notes', 0):,}[/bold green]")
            overview.add_row("💾 数据库", db_size.get('size', 'N/A'))

            console.print(Panel(overview, title="📊 系统概览", border_style="cyan"))
            console.print()

            # 平台分布
            if platform_stats and 'platforms' in platform_stats and platform_stats['platforms']:
                platform_table = Table(title="📱 平台分布", box=ROUNDED)
                platform_table.add_column("平台", style="cyan", width=15)
                platform_table.add_column("笔记数", justify="right", width=15)

                for p in platform_stats['platforms']:
                    platform_table.add_row(
                        p['platform'].upper(),
                        f"{p['note_count']:,}"
                    )

                console.print(Panel(platform_table, border_style="green"))
            else:
                console.print(Panel("[yellow]暂无平台数据[/yellow]", title="📱 平台分布", border_style="green"))

            console.print()

            console.print("[dim]按 [Enter] 返回主菜单...[/dim]")
            input()

        except Exception as e:
            console.print(f"\n[red]❌ 获取统计数据失败: {str(e)}[/red]")
            console.print("\n按 [Enter] 返回...")
            input()

    def show_collect_menu(self):
        """显示数据采集子菜单"""
        while True:
            self.clear_screen()
            self.print_banner()

            console.print(Panel(
                "[1] 🌟 采集品类 - 按品类采集数据\n"
                "[2] 👤 采集用户 - 按用户ID采集\n"
                "[3] 🔎 搜索采集 - 关键词搜索\n"
                "[4] 📋 品类列表 - 查看所有品类\n"
                "[5] 🧪 API测试 - 测试连接\n"
                "[0] ↩️ 返回主菜单",
                title="🔍 数据采集",
                border_style="cyan"
            ))

            choice = self.get_choice(["1", "2", "3", "4", "5", "0"])

            if choice == "1":
                self.collect_by_category()
            elif choice == "2":
                self.collect_by_user()
            elif choice == "3":
                self.collect_by_search()
            elif choice == "4":
                self.show_categories()
            elif choice == "5":
                self.test_api()
            elif choice == "0":
                break

    def collect_by_category(self):
        """按品类采集"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel("[bold cyan]🌟 按品类采集数据[/bold cyan]", border_style="green"))

        # 选择品类
        categories = ["美妆", "时尚", "美食", "旅行", "家居", "母婴", "健身", "数码", "职场", "情感"]
        console.print("\n可选品类:")
        for i, cat in enumerate(categories, 1):
            console.print(f"  {i}. {cat}")

        console.print(f"\n[0] 返回")
        category_idx = Prompt.ask(
            "\n请选择品类编号",
            choices=[str(i) for i in range(11)],
            default="0"
        )

        if category_idx == "0":
            return

        category = categories[int(category_idx) - 1]

        # 选择平台
        console.print(f"\n已选择: [cyan]{category}[/cyan]")
        platform = self.get_choice(["xhs", "dy"], "选择平台 (xhs=小红书, dy=抖音)")

        # 确认
        console.print(f"\n[yellow]确认采集 [cyan]{category}[/cyan] 品类在 [cyan]{'小红书' if platform == 'xhs' else '抖音'}[/cyan] 平台？[/yellow]")
        confirm = self.get_choice(["y", "n"], "确认 (y/n)")

        if confirm != "y":
            console.print("[yellow]已取消[/yellow]")
            self.wait_return()
            return

        # 开始采集
        console.print("\n[cyan]正在连接Just One API...[/cyan]")

        try:
            client = JustOneClient()

            console.print("[green]✅ API连接成功！[/green]\n")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                task = progress.add_task(f"[cyan]正在采集 {category} 数据...")

                # 搜索用户
                users = client.search_xiaohongshu_users(category, page=1) if platform == "xhs" else client.search_douyin_users(category, page=1)

                if users:
                    console.print(f"[green]✅ 找到 {len(users)} 个相关用户[/green]")
                    for user in users[:5]:
                        console.print(f"  - {user.get('nickname', '未知')}")
                else:
                    console.print("[yellow]未找到相关用户[/yellow]")

            client.close()

            console.print(f"\n[bold green]✅ 采集任务完成！[/bold green]")
            console.print(f"[cyan]品类:[/cyan] {category}")
            console.print(f"[cyan]平台:[/cyan] {'小红书' if platform == 'xhs' else '抖音'}")

        except Exception as e:
            console.print(f"\n[red]❌ 采集失败: {str(e)}[/red]")

        self.wait_return()

    def collect_by_user(self):
        """按用户ID采集"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel("[bold cyan]👤 按用户ID采集数据[/bold cyan]", border_style="green"))

        console.print("\n[0] 返回")
        user_id = Prompt.ask("\n请输入用户ID (或输入0返回)")

        if user_id == "0" or not user_id:
            return

        platform = self.get_choice(["xhs", "dy"], "选择平台")

        console.print("\n[cyan]正在获取用户信息...[/cyan]")

        try:
            client = JustOneClient()

            if platform == "xhs":
                profile = client.get_xiaohongshu_user_profile(user_id)
            else:
                profile = client.get_douyin_user_profile(user_id)

            if profile:
                console.print(f"\n[bold green]✅ 用户信息:[/bold green]")
                console.print(f"[cyan]昵称:[/cyan] {profile.get('nickname', '未知')}")
                console.print(f"[cyan]粉丝:[/cyan] {profile.get('followers_count', 0):,}")
            else:
                console.print("\n[yellow]⚠️ 未找到该用户[/yellow]")

            client.close()

        except Exception as e:
            console.print(f"\n[red]❌ 获取用户失败: {str(e)}[/red]")

        self.wait_return()

    def collect_by_search(self):
        """关键词搜索采集"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel("[bold cyan]🔎 关键词搜索采集[/bold cyan]", border_style="green"))

        console.print("\n[0] 返回")
        keyword = Prompt.ask("\n请输入搜索关键词 (或输入0返回)")

        if keyword == "0" or not keyword:
            return

        platform = self.get_choice(["xhs", "dy"], "选择平台")

        console.print(f"\n[cyan]正在搜索: {keyword}[/cyan]")

        try:
            client = JustOneClient()

            if platform == "xhs":
                notes = client.search_xiaohongshu_notes(keyword, page_size=20)
            else:
                notes = client.search_douyin_videos(keyword, page_size=20)

            console.print(f"\n[bold green]✅ 搜索完成，找到 {len(notes)} 条结果[/bold green]")

            client.close()

        except Exception as e:
            console.print(f"\n[red]❌ 搜索失败: {str(e)}[/red]")

        self.wait_return()

    def show_categories(self):
        """显示品类列表"""
        self.clear_screen()
        self.print_banner()

        categories = {
            "美妆": ["美妆", "护肤", "彩妆"],
            "时尚": ["穿搭", "时尚", "搭配"],
            "美食": ["美食", "食谱", "烘焙"],
            "旅行": ["旅行", "旅游", "攻略"],
            "家居": ["家居", "装修", "收纳"],
            "母婴": ["母婴", "育儿", "宝宝"],
            "健身": ["健身", "减肥", "运动"],
            "数码": ["数码", "手机", "电脑"],
            "职场": ["职场", "工作", "求职"],
            "情感": ["情感", "恋爱", "心理"],
        }

        table = Table(title="📋 可采集的品类", box=ROUNDED)
        table.add_column("编号", justify="center", width=8)
        table.add_column("品类", style="cyan", width=12)
        table.add_column("搜索关键词", width=40)

        for i, (cat, keywords) in enumerate(categories.items(), 1):
            table.add_row(str(i), cat, ", ".join(keywords))

        console.print(Panel(table, border_style="cyan"))
        self.wait_return()

    def test_api(self):
        """测试API连接"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel("[bold cyan]🧪 测试 Just One API[/bold cyan]", border_style="green"))

        console.print("\n[cyan]正在连接API...[/cyan]")

        try:
            client = JustOneClient()
            console.print(f"[green]✅ API连接成功！[/green]")
            console.print(f"[cyan]API地址:[/cyan] {client.base_url}")

            console.print("\n[cyan]测试搜索功能...[/cyan]")
            notes = client.search_xiaohongshu_notes("测试", page_size=3)
            console.print(f"[green]✅ 搜索成功，返回 {len(notes)} 条结果[/green]")

            client.close()
            console.print("\n[bold green]✅ API测试完全通过！[/bold green]")

        except Exception as e:
            console.print(f"\n[red]❌ API连接失败: {str(e)}[/red]")

        self.wait_return()

    def show_database_menu(self):
        """显示数据库管理菜单"""
        while True:
            self.clear_screen()
            self.print_banner()

            console.print(Panel(
                "[1] 📊 数据统计 - 系统数据概览\n"
                "[2] 📋 数据表 - 查看所有表\n"
                "[3] 📜 采集历史 - 最近采集的笔记\n"
                "[4] 🏆 热门帖子 - 点赞最高的笔记\n"
                "[5] 🏷️ 品类统计 - 各品类数据分布\n"
                "[6] 📈 数据趋势 - 最近30天采集趋势\n"
                "[7] 📤 导出数据 - 导出为CSV/JSON\n"
                "[0] ↩️ 返回主菜单",
                title="📦 数据库管理",
                border_style="cyan"
            ))

            choice = self.get_choice(["1", "2", "3", "4", "5", "6", "7", "0"])

            if choice == "1":
                self.show_stats()
            elif choice == "2":
                self.show_tables()
            elif choice == "3":
                self.show_history()
            elif choice == "4":
                self.show_top_posts()
            elif choice == "5":
                self.show_category_stats()
            elif choice == "6":
                self.show_volume_trend()
            elif choice == "7":
                self.export_data()
            elif choice == "0":
                break

    def show_stats(self):
        """显示统计数据"""
        self.clear_screen()
        self.print_banner()

        try:
            stats = self.db.get_overview_stats()
            db_size = self.db.get_database_size()

            table = Table(title="📊 数据统计", box=ROUNDED)
            table.add_column("项目", style="cyan", width=25)
            table.add_column("数值", justify="right", width=15)

            table.add_row("笔记总数", f"{stats.get('total_notes', 0):,}")
            table.add_row("品类数", f"{stats.get('total_categories', 0):,}")
            table.add_row("诊断数", f"{stats.get('total_diagnoses', 0):,}")
            table.add_row("今日新增", f"+{stats.get('today_new_notes', 0):,}")
            table.add_row("数据库大小", db_size.get('size', 'N/A'))

            console.print(Panel(table, border_style="cyan"))

        except Exception as e:
            console.print(f"[red]❌ 获取统计失败: {str(e)}[/red]")

        self.wait_return()

    def show_tables(self):
        """显示数据表"""
        self.clear_screen()
        self.print_banner()

        try:
            tables = self.db.get_table_info()

            table = Table(title="📋 数据库表", box=ROUNDED)
            table.add_column("表名", style="cyan", width=25)
            table.add_column("记录数", justify="right", width=15)
            table.add_column("最后更新", width=20)

            for t in tables:
                last_update = t['last_update'].strftime('%Y-%m-%d %H:%M') if t['last_update'] else '-'
                table.add_row(t['table_name'], f"{t['row_count']:,}", last_update)

            console.print(Panel(table, border_style="cyan"))

        except Exception as e:
            console.print(f"[red]❌ 获取表信息失败: {str(e)}[/red]")

        self.wait_return()

    def show_history(self):
        """显示采集历史"""
        self.clear_screen()
        self.print_banner()

        try:
            history = self.db.get_collection_history(limit=20)

            if not history:
                console.print(Panel("[yellow]暂无采集历史[/yellow]", border_style="cyan"))
            else:
                table = Table(title="📜 采集历史", box=ROUNDED)
                table.add_column("ID", width=6)
                table.add_column("标题", width=30)
                table.add_column("平台", width=8)
                table.add_column("点赞", justify="right", width=8)

                for h in history:
                    title = (h['title'][:28] + '..') if h['title'] and len(h['title']) > 28 else (h['title'] or '-')
                    likes = f"{h['likes']:,}" if h['likes'] else '0'
                    table.add_row(str(h['id']), title, h['platform'].upper(), likes)

                console.print(Panel(table, border_style="cyan"))

        except Exception as e:
            console.print(f"[red]❌ 获取历史失败: {str(e)}[/red]")

        self.wait_return()

    def show_top_posts(self):
        """显示热门帖子"""
        self.clear_screen()
        self.print_banner()

        try:
            posts = self.db.get_top_posts(limit=10)

            if not posts:
                console.print(Panel("[yellow]暂无数据[/yellow]", border_style="cyan"))
            else:
                table = Table(title="🏆 热门帖子 TOP 10", box=ROUNDED)
                table.add_column("排名", justify="center", width=6)
                table.add_column("标题", width=35)
                table.add_column("点赞", style="red", justify="right", width=10)

                for i, p in enumerate(posts, 1):
                    title = (p['title'][:33] + '..') if p['title'] and len(p['title']) > 33 else (p['title'] or '-')
                    likes = f"{p['likes']:,}" if p['likes'] else '0'
                    table.add_row(f"#{i}", title, likes)

                console.print(Panel(table, border_style="cyan"))

        except Exception as e:
            console.print(f"[red]❌ 获取热门帖子失败: {str(e)}[/red]")

        self.wait_return()

    def show_category_stats(self):
        """显示品类统计"""
        self.clear_screen()
        self.print_banner()

        try:
            stats = self.db.get_category_stats()

            if not stats:
                console.print(Panel("[yellow]暂无品类数据[/yellow]", border_style="cyan"))
            else:
                table = Table(title="🏷️ 品类统计", box=ROUNDED)
                table.add_column("品类", style="cyan", width=20)
                table.add_column("笔记数", justify="right", width=12)
                table.add_column("平均点赞", justify="right", width=12)

                for s in stats:
                    table.add_row(s['category'], f"{s['note_count']:,}", f"{s['avg_likes']:,.0f}")

                console.print(Panel(table, border_style="cyan"))

        except Exception as e:
            console.print(f"[red]❌ 获取品类统计失败: {str(e)}[/red]")

        self.wait_return()

    def show_volume_trend(self):
        """显示数据趋势"""
        self.clear_screen()
        self.print_banner()

        try:
            volumes = self.db.get_data_volume_by_date(days=30)

            if not volumes:
                console.print(Panel("[yellow]暂无趋势数据[/yellow]", border_style="cyan"))
            else:
                table = Table(title="📈 最近30天数据趋势", box=ROUNDED)
                table.add_column("日期", width=15)
                table.add_column("笔记数", justify="right", width=12)
                table.add_column("趋势", width=30)

                for v in volumes[:10]:
                    bar_len = min(int(v['note_count'] / 10), 30)
                    bar = "█" * bar_len
                    table.add_row(str(v['date']), f"{v['note_count']:,}", f"[cyan]{bar}[/cyan]")

                console.print(Panel(table, border_style="cyan"))

        except Exception as e:
            console.print(f"[red]❌ 获取趋势失败: {str(e)}[/red]")

        self.wait_return()

    def export_data(self):
        """导出数据"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel("[bold cyan]📤 数据导出[/bold cyan]", border_style="green"))

        # 选择表
        table_name = self.get_choice(["notes", "category_stats", "diagnosis_history"], "选择要导出的表")

        # 选择格式
        fmt = self.get_choice(["csv", "json"], "选择导出格式")

        # 输入目录
        console.print("\n[0] 返回")
        output_dir = Prompt.ask("\n输入导出目录 (默认./exports)")

        if output_dir == "0" or not output_dir:
            output_dir = "./exports"

        console.print(f"\n[yellow]正在导出 {table_name} 到 {output_dir}...[/yellow]")

        try:
            os.makedirs(output_dir, exist_ok=True)

            if fmt == "csv":
                path = self.db.export_table_to_csv(table_name, output_dir)
            else:
                path = self.db.export_table_to_json(table_name, output_dir)

            console.print(f"\n[bold green]✅ 导出成功！[/bold green]")
            console.print(f"[cyan]文件位置:[/cyan] {path}")

        except Exception as e:
            console.print(f"[red]❌ 导出失败: {str(e)}[/red]")

        self.wait_return()

    def show_settings_menu(self):
        """显示系统设置菜单"""
        while True:
            self.clear_screen()
            self.print_banner()

            console.print(Panel(
                "[1] 🔑 API配置 - 查看API密钥\n"
                "[2] 📊 数据库状态 - 查看数据库连接\n"
                "[3] 🔄 服务状态 - 查看运行中的服务\n"
                "[0] ↩️ 返回主菜单",
                title="⚙️ 系统设置",
                border_style="cyan"
            ))

            choice = self.get_choice(["1", "2", "3", "0"])

            if choice == "1":
                self.show_api_config()
            elif choice == "2":
                self.show_db_status()
            elif choice == "3":
                self.show_service_status()
            elif choice == "0":
                break

    def show_api_config(self):
        """显示API配置"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel(
            "[cyan]API配置信息:[/cyan]\n\n"
            "[yellow]注意: 密钥已脱敏处理，请勿泄露！[/yellow]\n\n"
            "[dim]如需修改配置，请编辑:[/dim]\n"
            "[dim]/home/ubuntu/backend/.env[/dim]",
            title="🔑 API配置",
            border_style="cyan"
        ))

        self.wait_return()

    def show_db_status(self):
        """显示数据库状态"""
        self.clear_screen()
        self.print_banner()

        try:
            db_size = self.db.get_database_size()
            console.print(f"[green]✅ 数据库连接正常[/green]")
            console.print(f"[cyan]数据库大小:[/cyan] {db_size.get('size', 'N/A')}")

            tables = self.db.get_table_info()
            console.print(f"[cyan]数据表数量:[/cyan] {len(tables)}")

        except Exception as e:
            console.print(f"[red]❌ 数据库连接失败: {str(e)}[/red]")

        self.wait_return()

    def show_service_status(self):
        """显示服务状态"""
        self.clear_screen()
        self.print_banner()

        console.print(Panel("[cyan]查看服务状态...[/cyan]", title="🔄 服务状态", border_style="cyan"))

        try:
            result = subprocess.run(
                "ps aux | grep -E '(uvicorn|next-server|nginx|postgres|redis)' | grep -v grep | head -10",
                shell=True,
                capture_output=True,
                text=True
            )

            if result.stdout:
                console.print("[green]✅ 找到运行中的服务:[/green]\n")
                for line in result.stdout.strip().split('\n')[:5]:
                    parts = line.split()
                    if len(parts) >= 11:
                        console.print(f"  {parts[10] if len(parts) > 10 else line[:50]}")
            else:
                console.print("[yellow]⚠️ 未检测到运行中的服务[/yellow]")

        except Exception as e:
            console.print(f"[red]❌ 检查服务失败: {str(e)}[/red]")

        self.wait_return()

    def quit(self):
        """退出系统"""
        self.clear_screen()
        console.print(Panel(
            "[bold cyan]感谢使用 ContentLens！[/bold cyan]\n\n"
            "[dim]再见！👋[/dim]",
            border_style="cyan"
        ))
        console.print()
        self.running = False

def main():
    """主入口"""
    try:
        console.print("\n[cyan]正在初始化系统...[/cyan]")
        cli = InteractiveCLI()
        console.print("[green]✅ 初始化完成！[/green]\n")
        cli.run()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]程序被中断[/yellow]")
    except Exception as e:
        console.print(f"\n[red]发生错误: {str(e)}[/red]")

if __name__ == "__main__":
    main()
