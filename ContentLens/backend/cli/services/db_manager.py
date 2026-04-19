"""
数据库管理服务
适配现有数据库表结构
"""
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from pathlib import Path
import pandas as pd

from cli.utils.logger import logger, console
from cli.utils.formatters import format_number, format_size, format_datetime

class DatabaseManager:
    """数据库管理服务 - 适配现有表结构"""

    def __init__(self, database_url: Optional[str] = None):
        if not database_url:
            from dotenv import load_dotenv
            load_dotenv()
            database_url = os.getenv(
                "DATABASE_URL",
                "postgresql://bigrnote:BigRNote2024!@localhost:5432/bigrnote"
            )

        # 转换为同步驱动
        sync_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
        self.engine = create_engine(sync_url, echo=False)
        self.Session = sessionmaker(bind=self.engine)
        logger.info("数据库连接已建立")

    def get_overview_stats(self) -> Dict[str, Any]:
        """获取数据概览统计"""
        stats = {}

        with self.engine.connect() as conn:
            # 笔记总数
            result = conn.execute(text("SELECT COUNT(*) FROM notes"))
            stats['total_notes'] = result.scalar() or 0

            # 品类数
            result = conn.execute(text("SELECT COUNT(DISTINCT category) FROM notes WHERE category IS NOT NULL"))
            stats['total_categories'] = result.scalar() or 0

            # 诊断总数
            result = conn.execute(text("SELECT COUNT(*) FROM diagnosis_history"))
            stats['total_diagnoses'] = result.scalar() or 0

            # 品类统计数
            result = conn.execute(text("SELECT COUNT(*) FROM category_stats"))
            stats['total_category_stats'] = result.scalar() or 0

        # 今日新增
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        with self.engine.connect() as conn:
            result = conn.execute(
                text("SELECT COUNT(*) FROM notes WHERE fetched_at >= :today"),
                {"today": today_start}
            )
            stats['today_new_notes'] = result.scalar() or 0

        return stats

    def get_platform_stats(self, platform: Optional[str] = None) -> Dict[str, Any]:
        """获取平台统计数据"""
        stats = {}

        with self.engine.connect() as conn:
            if platform:
                # 指定平台的统计
                result = conn.execute(
                    text("""
                        SELECT
                            COUNT(*) as note_count,
                            COALESCE(SUM(likes_count), 0) as total_likes,
                            COALESCE(SUM(comments_count), 0) as total_comments,
                            COALESCE(SUM(collects_count), 0) as total_collects
                        FROM notes
                        WHERE platform = :platform
                    """),
                    {"platform": platform}
                )
                row = result.fetchone()
                stats = {
                    'platform': platform,
                    'note_count': row[0] or 0,
                    'total_likes': row[1] or 0,
                    'total_comments': row[2] or 0,
                    'total_collects': row[3] or 0
                }
            else:
                # 所有平台的统计
                result = conn.execute(text("""
                    SELECT
                        platform,
                        COUNT(*) as note_count
                    FROM notes
                    GROUP BY platform
                    ORDER BY note_count DESC
                """))

                platforms = []
                for row in result:
                    platforms.append({
                        'platform': row[0],
                        'note_count': row[1]
                    })

                stats['platforms'] = platforms

        return stats

    def get_table_info(self) -> List[Dict[str, Any]]:
        """获取所有表的信息"""
        tables_info = []

        with self.engine.connect() as conn:
            # 获取所有表
            result = conn.execute(text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """))

            for row in result:
                table_name = row[0]

                # 获取表记录数
                count_result = conn.execute(
                    text(f"SELECT COUNT(*) FROM {table_name}")
                )
                row_count = count_result.scalar() or 0

                # 获取最后更新时间
                if row_count > 0:
                    try:
                        time_result = conn.execute(
                            text(f"SELECT MAX(fetched_at) FROM {table_name}")
                        )
                        last_update = time_result.scalar()
                    except:
                        try:
                            time_result = conn.execute(
                                text(f"SELECT MAX(created_at) FROM {table_name}")
                            )
                            last_update = time_result.scalar()
                        except:
                            last_update = None
                else:
                    last_update = None

                tables_info.append({
                    'table_name': table_name,
                    'row_count': row_count,
                    'last_update': last_update
                })

        return tables_info

    def get_collection_history(self, limit: int = 100, platform: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取采集历史"""
        history = []

        with self.engine.connect() as conn:
            query = """
                SELECT
                    id,
                    note_id,
                    title,
                    author_id,
                    platform,
                    published_at,
                    likes_count,
                    comments_count,
                    collects_count,
                    fetched_at
                FROM notes
            """

            params = {}
            if platform:
                query += " WHERE platform = :platform"
                params['platform'] = platform

            query += " ORDER BY fetched_at DESC LIMIT :limit"
            params['limit'] = limit

            result = conn.execute(text(query), params)

            for row in result:
                history.append({
                    'id': row[0],
                    'note_id': row[1],
                    'title': row[2][:50] + '...' if row[2] and len(row[2]) > 50 else row[2],
                    'author': row[3],
                    'platform': row[4],
                    'published_at': row[5],
                    'likes': row[6],
                    'comments': row[7],
                    'collects': row[8],
                    'collected_at': row[9]
                })

        return history

    def get_data_volume_by_date(self, days: int = 30) -> List[Dict[str, Any]]:
        """获取每日数据量"""
        volumes = []
        start_date = datetime.now() - timedelta(days=days)

        with self.engine.connect() as conn:
            result = conn.execute(
                text("""
                    SELECT
                        DATE(fetched_at) as date,
                        COUNT(*) as note_count
                    FROM notes
                    WHERE fetched_at >= :start_date
                    GROUP BY DATE(fetched_at)
                    ORDER BY date DESC
                """),
                {"start_date": start_date}
            )

            for row in result:
                volumes.append({
                    'date': row[0],
                    'note_count': row[1]
                })

        return volumes

    def get_database_size(self) -> Dict[str, Any]:
        """获取数据库大小"""
        with self.engine.connect() as conn:
            result = conn.execute(text("""
                SELECT
                    pg_size_pretty(pg_database_size(current_database())) as size,
                    pg_database_size(current_database()) as size_bytes
            """))

            row = result.fetchone()
            return {
                'size': row[0],
                'size_bytes': row[1]
            }

    def export_table_to_csv(self, table_name: str, output_path: str, limit: int = 10000) -> str:
        """导出表数据到CSV"""
        with self.engine.connect() as conn:
            query = f"SELECT * FROM {table_name} LIMIT :limit"
            df = pd.read_sql(text(query), conn, params={"limit": limit})

        output_file = Path(output_path) / f"{table_name}.csv"
        df.to_csv(output_file, index=False, encoding='utf-8-sig')

        logger.info(f"已导出 {len(df)} 条记录到 {output_file}")
        return str(output_file)

    def export_table_to_json(self, table_name: str, output_path: str, limit: int = 10000) -> str:
        """导出表数据到JSON"""
        with self.engine.connect() as conn:
            query = f"SELECT * FROM {table_name} LIMIT :limit"
            df = pd.read_sql(text(query), conn, params={"limit": limit})

        output_file = Path(output_path) / f"{table_name}.json"
        df.to_json(output_file, orient='records', force_ascii=False, indent=2)

        logger.info(f"已导出 {len(df)} 条记录到 {output_file}")
        return str(output_file)

    def get_top_posts(self, platform: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """获取热门帖子"""
        posts = []

        with self.engine.connect() as conn:
            query = """
                SELECT
                    id,
                    title,
                    author_id,
                    platform,
                    likes_count,
                    comments_count,
                    collects_count,
                    published_at
                FROM notes
            """

            params = {}
            if platform:
                query += " WHERE platform = :platform"
                params['platform'] = platform

            query += """
                ORDER BY likes_count DESC
                LIMIT :limit
            """
            params['limit'] = limit

            result = conn.execute(text(query), params)

            for row in result:
                posts.append({
                    'id': row[0],
                    'title': row[1][:60] + '...' if row[1] and len(row[1]) > 60 else row[1],
                    'author': row[2],
                    'platform': row[3],
                    'likes': row[4],
                    'comments': row[5],
                    'collects': row[6],
                    'published_at': row[7]
                })

        return posts

    def get_category_stats(self) -> List[Dict[str, Any]]:
        """获取品类统计"""
        stats = []

        with self.engine.connect() as conn:
            result = conn.execute(text("""
                SELECT
                    category,
                    COUNT(*) as note_count,
                    AVG(likes_count) as avg_likes,
                    SUM(likes_count) as total_likes
                FROM notes
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY note_count DESC
            """))

            for row in result:
                stats.append({
                    'category': row[0],
                    'note_count': row[1],
                    'avg_likes': round(row[2] or 0, 2),
                    'total_likes': row[3] or 0
                })

        return stats
