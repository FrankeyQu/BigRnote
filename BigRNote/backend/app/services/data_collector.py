"""
数据采集服务
支持多源数据采集和验证
"""
from __future__ import annotations

import httpx
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime
from dataclasses import dataclass

logger = logging.getLogger("bigrnote.collector")


@dataclass
class NoteData:
    """笔记数据"""
    note_id: str
    platform: str
    category: str
    title: str
    content: str
    images: List[str]
    videos: List[str]
    tags: List[Dict[str, Any]]
    likes_count: int
    collects_count: int
    comments_count: int
    shares_count: int
    author_id: str
    published_at: datetime
    
    def to_dict(self) -> dict:
        return {
            "note_id": self.note_id,
            "platform": self.platform,
            "category": self.category,
            "title": self.title,
            "content": self.content,
            "images": self.images,
            "videos": self.videos,
            "tags": self.tags,
            "likes_count": self.likes_count,
            "collects_count": self.collects_count,
            "comments_count": self.comments_count,
            "shares_count": self.shares_count,
            "author_id": self.author_id,
            "published_at": self.published_at.isoformat() if self.published_at else None
        }


class DataCollector:
    """
    多源数据采集器
    """
    
    def __init__(self, api_key: str, api_url: str, provider: str = "default"):
        self.api_key = api_key
        self.api_url = api_url
        self.provider = provider
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        await self.client.aclose()
    
    async def collect_notes(
        self,
        category: str,
        limit: int = 100,
        min_engagement: int = 0
    ) -> List[NoteData]:
        """
        采集笔记数据
        """
        try:
            response = await self.client.get(
                f"{self.api_url}/notes",
                params={
                    "category": category,
                    "limit": limit,
                    "min_engagement": min_engagement,
                    "api_key": self.api_key
                }
            )
            response.raise_for_status()
            data = response.json()
            
            notes = []
            for item in data.get("notes", []):
                note = self._parse_note(item, category)
                if note:
                    notes.append(note)
            
            logger.info(f"成功采集 {len(notes)} 条 {category} 类别笔记")
            return notes
        
        except Exception as e:
            logger.error(f"数据采集失败: {e}")
            return []
    
    async def collect_by_keyword(
        self,
        keyword: str,
        limit: int = 50
    ) -> List[NoteData]:
        """
        按关键词采集
        """
        try:
            response = await self.client.get(
                f"{self.api_url}/search",
                params={
                    "keyword": keyword,
                    "limit": limit,
                    "api_key": self.api_key
                }
            )
            response.raise_for_status()
            data = response.json()
            
            notes = []
            for item in data.get("notes", []):
                note = self._parse_note(item, item.get("category", "unknown"))
                if note:
                    notes.append(note)
            
            return notes
        
        except Exception as e:
            logger.error(f"关键词搜索失败: {e}")
            return []
    
    async def collect_trending(self, category: Optional[str] = None) -> List[Dict]:
        """
        采集热门话题
        """
        try:
            params = {"api_key": self.api_key}
            if category:
                params["category"] = category
            
            response = await self.client.get(
                f"{self.api_url}/trending",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            return data.get("topics", [])
        
        except Exception as e:
            logger.error(f"热门话题采集失败: {e}")
            return []
    
    async def get_category_stats(self, category: str) -> Dict:
        """
        获取品类统计数据
        """
        try:
            response = await self.client.get(
                f"{self.api_url}/category/stats",
                params={
                    "category": category,
                    "api_key": self.api_key
                }
            )
            response.raise_for_status()
            return response.json()
        
        except Exception as e:
            logger.error(f"品类统计获取失败: {e}")
            return {}
    
    def _parse_note(self, data: Dict, default_category: str) -> Optional[NoteData]:
        """解析笔记数据"""
        try:
            return NoteData(
                note_id=data.get("note_id", ""),
                platform=data.get("platform", "xhs"),
                category=data.get("category", default_category),
                title=data.get("title", ""),
                content=data.get("content", ""),
                images=data.get("images", []),
                videos=data.get("videos", []),
                tags=data.get("tags", []),
                likes_count=int(data.get("likes_count", 0)),
                collects_count=int(data.get("collects_count", 0)),
                comments_count=int(data.get("comments_count", 0)),
                shares_count=int(data.get("shares_count", 0)),
                author_id=data.get("author_id", ""),
                published_at=datetime.fromisoformat(data["published_at"])
                if data.get("published_at")
                else datetime.now()
            )
        except Exception as e:
            logger.warning(f"笔记解析失败: {e}")
            return None


class DataValidator:
    """
    数据质量验证器
    """
    
    def __init__(self):
        self.min_title_length = 5
        self.max_title_length = 100
        self.min_content_length = 10
        self.max_content_length = 10000
        self.min_engagement = 0
    
    def validate(self, note: NoteData) -> tuple[bool, List[str]]:
        """
        验证数据质量
        返回: (是否通过, 问题列表)
        """
        issues = []
        
        # 标题验证
        if len(note.title) < self.min_title_length:
            issues.append(f"标题过短 ({len(note.title)} 字)")
        elif len(note.title) > self.max_title_length:
            issues.append(f"标题过长 ({len(note.title)} 字)")
        
        # 内容验证
        if len(note.content) < self.min_content_length:
            issues.append(f"内容过短 ({len(note.content)} 字)")
        elif len(note.content) > self.max_content_length:
            issues.append(f"内容过长 ({len(note.content)} 字)")
        
        # 互动验证
        total_engagement = (
            note.likes_count +
            note.collects_count +
            note.comments_count +
            note.shares_count
        )
        if total_engagement < self.min_engagement:
            issues.append(f"互动量过低 ({total_engagement})")
        
        # 重复检测
        if self._is_duplicate(note):
            issues.append("疑似重复内容")
        
        return len(issues) == 0, issues
    
    def _is_duplicate(self, note: NoteData) -> bool:
        """简单重复检测"""
        # 可以基于标题哈希等进行更复杂的检测
        return len(note.title) < 5 or len(note.content) < 20
    
    def batch_validate(self, notes: List[NoteData]) -> tuple[List[NoteData], List[Dict]]:
        """
        批量验证
        返回: (通过的数据, 被过滤的数据及原因)
        """
        valid_notes = []
        invalid_notes = []
        
        for note in notes:
            is_valid, issues = self.validate(note)
            if is_valid:
                valid_notes.append(note)
            else:
                invalid_notes.append({
                    "note": note.to_dict(),
                    "issues": issues
                })
        
        logger.info(f"数据验证完成: {len(valid_notes)}/{len(notes)} 通过")
        return valid_notes, invalid_notes


class DataAugmenter:
    """
    数据增强器 - 基于LLM的数据增强
    """
    
    def __init__(self, llm_client):
        self.llm = llm_client
    
    async def paraphrase_note(self, note: NoteData) -> Optional[NoteData]:
        """
        同义改写生成变体
        """
        prompt = f"""请对以下小红书笔记进行同义改写，保持核心信息不变，改变表达方式：

标题：{note.title}
正文：{note.content[:500]}

请返回JSON格式：
{{
    "title": "改写后的标题",
    "content": "改写后的正文"
}}"""
        
        try:
            response = await self.llm.chat([{"role": "user", "content": prompt}])
            import json
            data = json.loads(response)
            
            return NoteData(
                note_id=f"{note.note_id}_aug",
                platform=note.platform,
                category=note.category,
                title=data.get("title", note.title),
                content=data.get("content", note.content),
                images=note.images,
                videos=note.videos,
                tags=note.tags,
                likes_count=note.likes_count,
                collects_count=note.collects_count,
                comments_count=note.comments_count,
                shares_count=note.shares_count,
                author_id=note.author_id,
                published_at=note.published_at
            )
        except Exception as e:
            logger.error(f"数据增强失败: {e}")
            return None
