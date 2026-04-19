"""
Just One API 数据采集器
对接小红书和蒲公英API
"""
from __future__ import annotations

import httpx
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass

logger = logging.getLogger("bigrnote.justone")


@dataclass
class NoteData:
    """笔记数据"""
    note_id: str
    title: str
    content: str
    images: List[str]
    tags: List[str]
    likes_count: int
    collects_count: int
    comments_count: int
    shares_count: int
    published_at: Optional[datetime] = None
    author_id: str = ""

    def to_dict(self) -> Dict:
        return {
            "note_id": self.note_id,
            "title": self.title,
            "content": self.content,
            "images": self.images,
            "tags": self.tags,
            "likes_count": self.likes_count,
            "collects_count": self.collects_count,
            "comments_count": self.comments_count,
            "shares_count": self.shares_count,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "author_id": self.author_id
        }


@dataclass
class AccountData:
    """账号数据"""
    user_id: str
    nickname: str
    avatar: str
    bio: str
    verified: bool
    verified_type: str = ""
    follower_count: int = 0
    following_count: int = 0
    notes_count: int = 0
    total_likes: int = 0
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict:
        return {
            "user_id": self.user_id,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "bio": self.bio,
            "verified": self.verified,
            "verified_type": self.verified_type,
            "follower_count": self.follower_count,
            "following_count": self.following_count,
            "notes_count": self.notes_count,
            "total_likes": self.total_likes,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class JustOneCollector:
    """
    Just One API 数据采集器

    支持：
    - 小红书：账号信息、笔记列表、笔记详情、评论
    - 蒲公英：创作者数据、粉丝画像、内容标签
    """

    DEFAULT_BASE_URL = "https://api.justoneapi.com"

    def __init__(self, api_key: str, base_url: Optional[str] = None):
        self.api_key = api_key
        normalized_base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        if normalized_base_url.endswith("/api"):
            normalized_base_url = normalized_base_url[: -len("/api")]
        self.base_url = normalized_base_url
        self.xhs_base_url = f"{self.base_url}/api/xiaohongshu"
        self.pugongying_base_url = f"{self.base_url}/api/pugongying"
        self.client = httpx.AsyncClient(timeout=60.0)

    async def close(self):
        await self.client.aclose()

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Content-Type": "application/json"
        }

    def _with_token(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        merged = dict(params or {})
        merged["token"] = self.api_key
        return merged

    @staticmethod
    def _is_success(data: Dict[str, Any]) -> bool:
        return data.get("code") in {0, 200}

    @staticmethod
    def _looks_like_xhs_user_id(value: str) -> bool:
        return bool(value) and len(value) >= 20 and all(ch.isdigit() or ch.islower() for ch in value)

    @staticmethod
    def _pick_matching_user(users: List[Dict[str, Any]], keyword: str) -> Optional[Dict[str, Any]]:
        lowered = (keyword or "").strip().lower()
        if not users:
            return None
        for user in users:
            if str(user.get("red_id", "")).lower() == lowered:
                return user
            if str(user.get("id", "")).lower() == lowered:
                return user
        return users[0]

    # ============================================================
    # 小红书 API
    # ============================================================

    async def get_xhs_user_profile(self, user_id: str) -> Optional[Dict]:
        """
        获取小红书用户资料 (V3)

        文档: User Profile (V3)
        """
        try:
            if self._looks_like_xhs_user_id(user_id):
                return {"id": user_id, "user_id": user_id, "red_id": user_id}

            response = await self.client.get(
                f"{self.xhs_base_url}/search-user/v2",
                params=self._with_token({"keyword": user_id, "page": 1}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                users = data.get("data", {}).get("users", [])
                return self._pick_matching_user(users, user_id)
            else:
                logger.error(f"获取用户资料失败: {data.get('message')}")
                return None

        except Exception as e:
            logger.error(f"获取用户资料异常: {e}")
            return None

    async def get_xhs_user_notes(
        self,
        user_id: str,
        cursor: str = "",
        limit: int = 20
    ) -> Dict:
        """
        获取小红书用户笔记列表 (V4)

        文档: User Published Notes (V4)
        """
        try:
            response = await self.client.get(
                f"{self.xhs_base_url}/get-user-note-list/v4",
                params=self._with_token({
                    "userId": user_id,
                    "lastCursor": cursor
                }),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return {
                    "notes": data.get("data", {}).get("notes", []),
                    "cursor": data.get("data", {}).get("lastCursor", ""),
                    "has_more": data.get("data", {}).get("has_more", False)
                }
            else:
                logger.error(f"获取笔记列表失败: {data.get('message')}")
                return {"notes": [], "cursor": "", "has_more": False}

        except Exception as e:
            logger.error(f"获取笔记列表异常: {e}")
            return {"notes": [], "cursor": "", "has_more": False}

    async def get_xhs_note_details(self, note_id: str) -> Optional[Dict]:
        """
        获取小红书笔记详情 (V7)

        文档: Note Details (V7)
        """
        try:
            response = await self.client.get(
                f"{self.xhs_base_url}/get-note-detail/v7",
                params=self._with_token({"noteId": note_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            else:
                logger.error(f"获取笔记详情失败: {data.get('message')}")
                return None

        except Exception as e:
            logger.error(f"获取笔记详情异常: {e}")
            return None

    async def get_xhs_note_comments(
        self,
        note_id: str,
        cursor: str = "",
        limit: int = 20
    ) -> Dict:
        """
        获取小红书笔记评论 (V4)

        文档: Note Comments (V4)
        """
        try:
            response = await self.client.get(
                f"{self.xhs_base_url}/v4/note/comments",
                params=self._with_token({
                    "note_id": note_id,
                    "cursor": cursor,
                    "limit": limit
                }),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return {
                    "comments": data.get("data", {}).get("comments", []),
                    "cursor": data.get("data", {}).get("cursor", ""),
                    "has_more": data.get("data", {}).get("has_more", False)
                }
            else:
                return {"comments": [], "cursor": "", "has_more": False}

        except Exception as e:
            logger.error(f"获取评论异常: {e}")
            return {"comments": [], "cursor": "", "has_more": False}

    async def get_xhs_keyword_suggestions(self, keyword: str) -> List[Dict]:
        """
        获取小红书关键词建议

        文档: Keyword Suggestions
        """
        try:
            response = await self.client.get(
                f"{self.xhs_base_url}/keyword-suggestions",
                params=self._with_token({"keyword": keyword}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {}).get("suggestions", [])
            return []

        except Exception as e:
            logger.error(f"获取关键词建议异常: {e}")
            return []

    # ============================================================
    # 蒲公英 API
    # ============================================================

    async def get_pgy_creator_profile(self, user_id: str) -> Optional[Dict]:
        """
        获取蒲公英创作者资料 (V1)

        文档: Creator Profile (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/creator/profile",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return None

        except Exception as e:
            logger.error(f"获取创作者资料异常: {e}")
            return None

    async def get_pgy_data_summary(self, user_id: str) -> Optional[Dict]:
        """
        获取蒲公英数据概览 (V1)

        文档: Data Summary (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/creator/data-summary",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return None

        except Exception as e:
            logger.error(f"获取数据概览异常: {e}")
            return None

    async def get_pgy_follower_growth(
        self,
        user_id: str,
        start_date: str = "",
        end_date: str = ""
    ) -> List[Dict]:
        """
        获取蒲公英粉丝增长历史 (V1)

        文档: Follower Growth History (V1)
        """
        try:
            params = {"user_id": user_id}
            if start_date:
                params["start_date"] = start_date
            if end_date:
                params["end_date"] = end_date

            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/follower/growth-history",
                params=self._with_token(params),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {}).get("history", [])
            return []

        except Exception as e:
            logger.error(f"获取粉丝增长异常: {e}")
            return []

    async def get_pgy_follower_summary(self, user_id: str) -> Optional[Dict]:
        """
        获取蒲公英粉丝摘要 (V1)

        文档: Follower Summary (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/follower/summary",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return None

        except Exception as e:
            logger.error(f"获取粉丝摘要异常: {e}")
            return None

    async def get_pgy_core_metrics(self, user_id: str) -> Optional[Dict]:
        """
        获取蒲公英创作者核心指标 (V1)

        文档: Creator Core Metrics (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/creator/core-metrics",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return None

        except Exception as e:
            logger.error(f"获取核心指标异常: {e}")
            return None

    async def get_pgy_note_metrics(
        self,
        user_id: str,
        start_date: str = "",
        end_date: str = "",
        cursor: str = "",
        limit: int = 20
    ) -> Dict:
        """
        获取蒲公英笔记表现指标 (V1)

        文档: Note Performance Metrics (V1)
        """
        try:
            params = {
                "userId": user_id,
                "business": "DAILY_NOTE",
                "noteType": "PHOTO_TEXT_AND_VIDEO",
                "dateType": "DAY_30",
                "advertiseSwitch": "ALL",
            }

            response = await self.client.get(
                f"{self.base_url}/api/xiaohongshu-pgy/api/solar/kol/dataV3/notesRate/v1",
                params=self._with_token(params),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return {"notes": [], "cursor": "", "has_more": False}

        except Exception as e:
            logger.error(f"获取笔记指标异常: {e}")
            return {"notes": [], "cursor": "", "has_more": False}

    async def get_pgy_follower_distribution(self, user_id: str) -> Optional[Dict]:
        """
        获取蒲公英粉丝分布 (V1)

        文档: Follower Distribution (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/follower/distribution",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return None

        except Exception as e:
            logger.error(f"获取粉丝分布异常: {e}")
            return None

    async def get_pgy_content_tags(self, user_id: str) -> List[Dict]:
        """
        获取蒲公英内容标签 (V1)

        文档: Creator Content Tags (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/creator/content-tags",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {}).get("tags", [])
            return []

        except Exception as e:
            logger.error(f"获取内容标签异常: {e}")
            return []

    async def get_pgy_feature_tags(self, user_id: str) -> List[Dict]:
        """
        获取蒲公英特征标签 (V1)

        文档: Creator Feature Tags (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/creator/feature-tags",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {}).get("tags", [])
            return []

        except Exception as e:
            logger.error(f"获取特征标签异常: {e}")
            return []

    async def get_pgy_cost_effectiveness(self, user_id: str) -> Optional[Dict]:
        """
        获取蒲公英性价比分析 (V1)

        文档: Cost Effectiveness Analysis (V1)
        """
        try:
            response = await self.client.get(
                f"{self.pugongying_base_url}/v1/creator/cost-effectiveness",
                params=self._with_token({"user_id": user_id}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {})
            return None

        except Exception as e:
            logger.error(f"获取性价比分析异常: {e}")
            return None

    async def get_pgy_similar_creators(
        self,
        user_id: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        获取相似创作者 (V1)

        文档: Similar Creators (V1)
        """
        try:
            response = await self.client.get(
                f"{self.base_url}/api/xiaohongshu-pgy/api/solar/kol/get_similar_kol/v1",
                params=self._with_token({"userId": user_id, "pageNum": 1}),
                headers=self._get_headers()
            )
            response.raise_for_status()
            data = response.json()

            if self._is_success(data):
                return data.get("data", {}).get("kols", [])
            return []

        except Exception as e:
            logger.error(f"获取相似创作者异常: {e}")
            return []

    # ============================================================
    # 综合采集接口
    # ============================================================

    async def collect_account_full_data(self, user_id: str) -> Dict[str, Any]:
        """
        采集账号完整数据
        一次性获取所有相关数据
        """
        logger.info(f"开始采集账号 {user_id} 的完整数据")

        result = {
            "user_id": user_id,
            "collected_at": datetime.now().isoformat(),
            "success": False,
            "data": {}
        }

        try:
            xhs_profile = await self.get_xhs_user_profile(user_id)
            resolved_user_id = (
                (xhs_profile or {}).get("id")
                or (xhs_profile or {}).get("user_id")
                or user_id
            )

            pgy_metrics = await self.get_pgy_note_metrics(resolved_user_id)
            similar_creators = await self.get_pgy_similar_creators(resolved_user_id, limit=5)
            notes_result = await self.get_xhs_user_notes(resolved_user_id, limit=20)
            notes = notes_result.get("notes", [])

            content_tags = pgy_metrics.get("noteType", []) if isinstance(pgy_metrics, dict) else []
            pgy_content_tags = [
                item.get("contentTag")
                for item in content_tags
                if isinstance(item, dict) and item.get("contentTag")
            ]

            result["data"] = {
                "xhs_profile": xhs_profile,
                "resolved_user_id": resolved_user_id,
                "pgy_profile": {},
                "pgy_summary": {},
                "pgy_metrics": pgy_metrics,
                "pgy_distribution": {},
                "pgy_content_tags": pgy_content_tags,
                "pgy_follower_summary": {},
                "follower_growth": [],
                "pgy_cost": {},
                "similar_creators": similar_creators,
                "notes": notes
            }
            result["success"] = True

            logger.info(f"账号 {user_id} 数据采集完成")
            return result

        except Exception as e:
            logger.error(f"采集账号 {user_id} 数据失败: {e}")
            result["error"] = str(e)
            return result

    async def collect_note_full_data(self, note_id: str) -> Dict[str, Any]:
        """
        采集单条笔记完整数据
        """
        logger.info(f"开始采集笔记 {note_id} 的数据")

        result = {
            "note_id": note_id,
            "collected_at": datetime.now().isoformat(),
            "success": False,
            "data": {}
        }

        try:
            note_details = await self.get_xhs_note_details(note_id)
            comments_result = await self.get_xhs_note_comments(note_id, limit=50)

            result["data"] = {
                "note_details": note_details,
                "comments": comments_result.get("comments", [])
            }
            result["success"] = True

            logger.info(f"笔记 {note_id} 数据采集完成")
            return result

        except Exception as e:
            logger.error(f"采集笔记 {note_id} 数据失败: {e}")
            result["error"] = str(e)
            return result
