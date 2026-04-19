"""
Just One API 客户端
用于采集小红书、抖音等平台数据
"""
import os
import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from cli.utils.logger import logger, console
from cli.utils.formatters import format_timedelta

class JustOneClient:
    """Just One API 客户端"""

    # API端点
    BASE_URL = "https://api.justoneapi.com"

    # 支持的平台
    PLATFORMS = {
        'xhs': 'xiaohongshu',
        'dy': 'douyin',
        'ks': 'kuaishou'
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        from dotenv import load_dotenv
        load_dotenv()

        self.api_key = api_key or os.getenv("DATA_API_KEY")
        self.base_url = base_url or os.getenv("DATA_API_URL", self.BASE_URL)

        if not self.api_key:
            raise ValueError("DATA_API_KEY 未配置")

        # HTTP客户端
        self.client = httpx.Client(
            timeout=30.0,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
        )

        # 数据库连接
        database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://bigrnote:BigRNote2024!@localhost:5432/bigrnote"
        )
        sync_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
        self.db_engine = create_engine(sync_url, echo=False)
        self.Session = sessionmaker(bind=self.db_engine)

        logger.info(f"Just One API 客户端初始化完成")
        logger.info(f"API地址: {self.base_url}")

    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        """发送API请求"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        params = params or {}
        params['token'] = self.api_key

        try:
            response = self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP错误: {e.response.status_code}")
            logger.error(f"响应内容: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"请求失败: {str(e)}")
            raise

    def _post_request(self, endpoint: str, data: Dict = None) -> Dict:
        """发送POST请求"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        data = data or {}
        data['token'] = self.api_key

        try:
            response = self.client.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP错误: {e.response.status_code}")
            logger.error(f"响应内容: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"请求失败: {str(e)}")
            raise

    # ==================== 小红书API ====================

    def get_xiaohongshu_user_profile(self, user_id: str) -> Optional[Dict]:
        """获取小红书用户资料 V4"""
        try:
            data = self._make_request(
                "/api/xiaohongshu/get-user/v4",
                {"userId": user_id}
            )
            return data.get('data')
        except Exception as e:
            logger.error(f"获取用户资料失败: {str(e)}")
            return None

    def get_xiaohongshu_user_notes(self, user_id: str, page: int = 1, page_size: int = 20) -> List[Dict]:
        """获取小红书用户发布的笔记 V4"""
        try:
            last_cursor = None
            if page > 1:
                last_cursor = str(page)

            data = self._make_request(
                "/api/xiaohongshu/get-user-note-list/v4",
                {
                    "userId": user_id,
                    "lastCursor": last_cursor
                }
            )
            return data.get('data', {}).get('notes', [])
        except Exception as e:
            logger.error(f"获取用户笔记失败: {str(e)}")
            return []

    def get_xiaohongshu_note_details(self, note_id: str) -> Optional[Dict]:
        """获取小红书笔记详情 V1"""
        try:
            data = self._make_request(
                "/api/xiaohongshu/get-note-detail/v1",
                {"noteId": note_id}
            )
            return data.get('data')
        except Exception as e:
            logger.error(f"获取笔记详情失败: {str(e)}")
            return None

    def search_xiaohongshu_notes(self, keyword: str, page: int = 1, page_size: int = 20, sort: str = "general") -> List[Dict]:
        """搜索小红书笔记 V2"""
        try:
            data = self._make_request(
                "api/xiaohongshu/search-note/v2",
                {
                    "keyword": keyword,
                    "page": page,
                    "page_size": page_size,
                    "sort": sort
                }
            )
            data_section = data.get('data') or {}
            items = data_section.get('items') or []
            return [item.get('note', {}) for item in items]
        except Exception as e:
            logger.error(f"搜索笔记失败: {str(e)}")
            return []

    def search_xiaohongshu_users(self, keyword: str, page: int = 1) -> List[Dict]:
        """搜索小红书用户 V2"""
        try:
            data = self._make_request(
                "/api/xiaohongshu/search-user/v2",
                {
                    "keyword": keyword,
                    "page": page
                }
            )
            return data.get('data', {}).get('users', [])
        except Exception as e:
            logger.error(f"搜索用户失败: {str(e)}")
            return []

    # ==================== 抖音API ====================

    def get_douyin_user_profile(self, user_id: str) -> Optional[Dict]:
        """获取抖音用户资料 V3"""
        try:
            data = self._make_request(
                "api/v1/douyin/user/profile/v3",
                {"user_id": user_id}
            )
            return data.get('data')
        except Exception as e:
            logger.error(f"获取抖音用户资料失败: {str(e)}")
            return None

    def get_douyin_user_videos(self, user_id: str, page: int = 1, page_size: int = 20) -> List[Dict]:
        """获取抖音用户视频 V3"""
        try:
            data = self._make_request(
                "api/v1/douyin/user/published-videos/v3",
                {
                    "user_id": user_id,
                    "page": page,
                    "page_size": page_size
                }
            )
            return data.get('data', {}).get('videos', [])
        except Exception as e:
            logger.error(f"获取抖音视频失败: {str(e)}")
            return []

    def get_douyin_video_details(self, video_id: str) -> Optional[Dict]:
        """获取抖音视频详情 V2"""
        try:
            data = self._make_request(
                "api/v1/douyin/video/details/v2",
                {"video_id": video_id}
            )
            return data.get('data')
        except Exception as e:
            logger.error(f"获取视频详情失败: {str(e)}")
            return None

    def search_douyin_videos(self, keyword: str, page: int = 1, page_size: int = 20) -> List[Dict]:
        """搜索抖音视频 V4"""
        try:
            data = self._make_request(
                "api/v1/douyin/video/search/v4",
                {
                    "keyword": keyword,
                    "page": page,
                    "page_size": page_size
                }
            )
            return data.get('data', {}).get('videos', [])
        except Exception as e:
            logger.error(f"搜索抖音视频失败: {str(e)}")
            return []

    def search_douyin_users(self, keyword: str, page: int = 1) -> List[Dict]:
        """搜索抖音用户 V2"""
        try:
            data = self._make_request(
                "api/v1/douyin/user/search/v2",
                {
                    "keyword": keyword,
                    "page": page
                }
            )
            return data.get('data', {}).get('users', [])
        except Exception as e:
            logger.error(f"搜索抖音用户失败: {str(e)}")
            return []

    # ==================== 数据存储 ====================

    def save_note(self, note_data: Dict, platform: str, category: str = "默认") -> bool:
        """保存笔记到数据库"""
        with self.Session() as session:
            try:
                note_id = note_data.get('note_id', note_data.get('id', ''))
                author_id = note_data.get('user_id', note_data.get('author_id', note_data.get('author', {}).get('user_id', '')))
                title = note_data.get('title', '')
                content = note_data.get('content', note_data.get('desc', ''))

                # 检查是否已存在
                result = session.execute(
                    text("SELECT id FROM notes WHERE note_id = :note_id"),
                    {"note_id": note_id}
                )
                existing = result.fetchone()

                if existing:
                    # 更新
                    session.execute(
                        text("""
                            UPDATE notes SET
                                platform = :platform,
                                category = :category,
                                title = :title,
                                content = :content,
                                likes_count = :likes_count,
                                collects_count = :collects_count,
                                comments_count = :comments_count,
                                shares_count = :shares_count,
                                fetched_at = NOW()
                            WHERE id = :id
                        """),
                        {
                            "id": existing[0],
                            "platform": platform,
                            "category": category,
                            "title": title,
                            "content": content,
                            "likes_count": note_data.get('likes_count', note_data.get('liked_count', 0)),
                            "collects_count": note_data.get('collects_count', note_data.get('collected_count', 0)),
                            "comments_count": note_data.get('comments_count', note_data.get('comment_count', 0)),
                            "shares_count": note_data.get('shares_count', note_data.get('share_count', 0))
                        }
                    )
                else:
                    # 新增
                    session.execute(
                        text("""
                            INSERT INTO notes (
                                note_id, platform, category, title, content,
                                author_id, likes_count, collects_count, comments_count, shares_count,
                                published_at, fetched_at
                            ) VALUES (
                                :note_id, :platform, :category, :title, :content,
                                :author_id, :likes_count, :collects_count, :comments_count, :shares_count,
                                :published_at, NOW()
                            )
                        """),
                        {
                            "note_id": note_id,
                            "platform": platform,
                            "category": category,
                            "title": title,
                            "content": content,
                            "author_id": author_id,
                            "likes_count": note_data.get('likes_count', note_data.get('liked_count', 0)),
                            "collects_count": note_data.get('collects_count', note_data.get('collected_count', 0)),
                            "comments_count": note_data.get('comments_count', note_data.get('comment_count', 0)),
                            "shares_count": note_data.get('shares_count', note_data.get('share_count', 0)),
                            "published_at": note_data.get('published_at', datetime.now())
                        }
                    )

                session.commit()
                return True

            except Exception as e:
                session.rollback()
                logger.error(f"保存笔记失败: {str(e)}")
                return False

    def save_notes(self, notes: List[Dict], platform: str, category: str = "默认") -> int:
        """批量保存笔记"""
        saved_count = 0
        for note in notes:
            if self.save_note(note, platform, category):
                saved_count += 1
        return saved_count

    def close(self):
        """关闭连接"""
        self.client.close()
        self.db_engine.dispose()
