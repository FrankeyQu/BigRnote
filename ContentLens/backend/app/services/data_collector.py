import httpx
from typing import Optional
from app.core.config import get_settings

settings = get_settings()


class DataCollector:
    """
    第三方数据API收集器
    支持: 新榜、千瓜数据、巫师数据等
    """
    
    def __init__(self):
        self.api_key = settings.data_api_key
        self.api_url = settings.data_api_url
        self.provider = settings.data_api_provider
    
    async def get_account_info(
        self,
        platform: str,
        account_id: str,
    ) -> dict:
        """
        获取账号信息
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/account",
                params={
                    "platform": platform,
                    "account_id": account_id,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json()
    
    async def get_account_notes(
        self,
        platform: str,
        account_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        """
        获取账号笔记列表
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/notes",
                params={
                    "platform": platform,
                    "account_id": account_id,
                    "limit": limit,
                    "offset": offset,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json().get("notes", [])
    
    async def get_note_detail(
        self,
        platform: str,
        note_id: str,
    ) -> dict:
        """
        获取笔记详情
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/note",
                params={
                    "platform": platform,
                    "note_id": note_id,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json()
    
    async def get_note_comments(
        self,
        platform: str,
        note_id: str,
        limit: int = 100,
    ) -> list[dict]:
        """
        获取笔记评论
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/comments",
                params={
                    "platform": platform,
                    "note_id": note_id,
                    "limit": limit,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json().get("comments", [])
    
    async def get_trending_topics(
        self,
        platform: str,
        category: Optional[str] = None,
        time_range: str = "7d",
    ) -> list[dict]:
        """
        获取热门话题
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/trending",
                params={
                    "platform": platform,
                    "category": category,
                    "time_range": time_range,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json().get("topics", [])
    
    async def get_category_stats(
        self,
        platform: str,
        category: str,
    ) -> dict:
        """
        获取类目统计数据
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/category/stats",
                params={
                    "platform": platform,
                    "category": category,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json()
    
    async def search_notes(
        self,
        platform: str,
        keyword: str,
        category: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict]:
        """
        搜索笔记
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.api_url}/search",
                params={
                    "platform": platform,
                    "keyword": keyword,
                    "category": category,
                    "limit": limit,
                    "api_key": self.api_key,
                }
            )
            response.raise_for_status()
            return response.json().get("notes", [])


collector = DataCollector()


def get_collector() -> DataCollector:
    return collector
