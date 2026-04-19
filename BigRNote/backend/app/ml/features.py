"""
BigRNote 特征提取模块
基于三层架构：API数据 + LLM分析 + CV封面检测
"""
from __future__ import annotations

import re
try:
    import jieba
except ImportError:  # pragma: no cover - fallback for lightweight dev environments
    jieba = None
import numpy as np
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime


# ============================================================
# 第一层：API数据特征
# ============================================================

@dataclass
class APIDataFeatures:
    """API获取的数据特征 (30+维)"""

    likes_count: int = 0
    collects_count: int = 0
    comments_count: int = 0
    shares_count: int = 0
    play_count: int = 0

    engagement_rate: float = 0.0
    like_rate: float = 0.0
    collect_rate: float = 0.0
    comment_rate: float = 0.0
    CES_score: float = 0.0

    follower_count: int = 0
    following_count: int = 0
    notes_count: int = 0
    verified: bool = False
    account_age_days: int = 0

    follower_growth_7d: float = 0.0
    follower_growth_30d: float = 0.0
    follower_growth_rate: float = 0.0

    avg_engagement: float = 0.0
    content_frequency: float = 0.0
    vertical_score: float = 0.0

    fan_age_distribution: Dict = field(default_factory=dict)
    fan_gender_ratio: Dict = field(default_factory=dict)
    fan_city_distribution: Dict = field(default_factory=dict)
    fan_interests: List = field(default_factory=list)

    @classmethod
    def from_api_response(cls, api_data: Dict) -> "APIDataFeatures":
        """从API响应创建特征"""
        features = cls()

        likes = api_data.get("likes_count", 0) or 0
        collects = api_data.get("collects_count", 0) or 0
        comments = api_data.get("comments_count", 0) or 0
        shares = api_data.get("shares_count", 0) or 0
        plays = api_data.get("play_count", 0) or api_data.get("exposure_count", 0) or 1

        features.likes_count = int(likes)
        features.collects_count = int(collects)
        features.comments_count = int(comments)
        features.shares_count = int(shares)
        features.play_count = int(plays)

        total_engagement = likes + collects + comments + shares
        features.engagement_rate = total_engagement / max(plays, 1)
        features.like_rate = likes / max(plays, 1)
        features.collect_rate = collects / max(plays, 1)
        features.comment_rate = comments / max(plays, 1)

        features.CES_score = comments * 2 + collects * 1.5 + likes

        features.follower_count = api_data.get("follower_count", 0) or 0
        features.following_count = api_data.get("following_count", 0) or 0
        features.notes_count = api_data.get("notes_count", 0) or 0
        features.verified = api_data.get("verified", False)

        if api_data.get("created_at"):
            created = api_data["created_at"]
            if isinstance(created, str):
                created = datetime.fromisoformat(created.replace("Z", "+00:00"))
            features.account_age_days = (datetime.now() - created).days

        features.follower_growth_7d = api_data.get("follower_growth_7d", 0) or 0
        features.follower_growth_30d = api_data.get("follower_growth_30d", 0) or 0
        if features.follower_count > 0 and features.follower_growth_30d > 0:
            features.follower_growth_rate = features.follower_growth_30d / features.follower_count

        features.avg_engagement = api_data.get("avg_engagement", 0) or 0
        features.content_frequency = api_data.get("content_frequency", 0) or 0
        features.vertical_score = api_data.get("vertical_score", 0) or 0

        features.fan_age_distribution = api_data.get("fan_age_distribution", {})
        features.fan_gender_ratio = api_data.get("fan_gender_ratio", {})
        features.fan_city_distribution = api_data.get("fan_city_distribution", {})
        features.fan_interests = api_data.get("fan_interests", [])

        return features

    def to_vector(self) -> List:
        """转换为特征向量"""
        data = asdict(self)
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                data[key] = 0
        return list(data.values())


# ============================================================
# 第二层：LLM分析特征
# ============================================================

@dataclass
class LLMAnalysisFeatures:
    """LLM分析的数据特征 (40+维)"""

    title_type: str = "unknown"
    title_pain_point_score: float = 0.0
    title_number_score: float = 0.0
    title_suspense_score: float = 0.0
    title_emotion_score: float = 0.0
    title_promise_score: float = 0.0
    title_keyword_density: float = 0.0
    title_length_score: float = 0.0
    title_attraction_score: float = 0.0

    content_info_density: float = 0.0
    content_originality: float = 0.0
    content_scene_score: float = 0.0
    content_altruism_score: float = 0.0
    content_trust_score: float = 0.0
    content_structure_score: float = 0.0
    content_readability: float = 0.0
    content_emotion_score: float = 0.0
    content_hook_score: float = 0.0
    content_cta_score: float = 0.0

    tag_explosion_score: float = 0.0
    tag_hot_score: float = 0.0
    tag_competition_level: str = "medium"
    tag_match_score: float = 0.0
    tag_diversity: float = 0.0

    overall_title_score: float = 0.0
    overall_content_score: float = 0.0
    overall_tag_score: float = 0.0
    content_quality_tier: str = "C"

    issues: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)

    @classmethod
    def from_llm_response(cls, llm_result: Dict) -> "LLMAnalysisFeatures":
        """从LLM响应创建特征"""
        features = cls()

        title_analysis = llm_result.get("title_analysis", {})
        features.title_type = title_analysis.get("type", "unknown")
        features.title_pain_point_score = title_analysis.get("pain_point_score", 0)
        features.title_number_score = title_analysis.get("number_score", 0)
        features.title_suspense_score = title_analysis.get("suspense_score", 0)
        features.title_emotion_score = title_analysis.get("emotion_score", 0)
        features.title_promise_score = title_analysis.get("promise_score", 0)
        features.title_keyword_density = title_analysis.get("keyword_density", 0)
        features.title_length_score = title_analysis.get("length_score", 0)
        features.title_attraction_score = title_analysis.get("attraction_score", 0)

        content_analysis = llm_result.get("content_analysis", {})
        features.content_info_density = content_analysis.get("info_density", 0)
        features.content_originality = content_analysis.get("originality", 0)
        features.content_scene_score = content_analysis.get("scene_score", 0)
        features.content_altruism_score = content_analysis.get("altruism_score", 0)
        features.content_trust_score = content_analysis.get("trust_score", 0)
        features.content_structure_score = content_analysis.get("structure_score", 0)
        features.content_readability = content_analysis.get("readability", 0)
        features.content_emotion_score = content_analysis.get("emotion_score", 0)
        features.content_hook_score = content_analysis.get("hook_score", 0)
        features.content_cta_score = content_analysis.get("cta_score", 0)

        tag_analysis = llm_result.get("tag_analysis", {})
        features.tag_explosion_score = tag_analysis.get("explosion_score", 0)
        features.tag_hot_score = tag_analysis.get("hot_score", 0)
        features.tag_competition_level = tag_analysis.get("competition_level", "medium")
        features.tag_match_score = tag_analysis.get("match_score", 0)
        features.tag_diversity = tag_analysis.get("diversity", 0)

        features.overall_title_score = llm_result.get("title_score", 0)
        features.overall_content_score = llm_result.get("content_score", 0)
        features.overall_tag_score = llm_result.get("tag_score", 0)
        features.content_quality_tier = llm_result.get("tier", "C")

        features.issues = llm_result.get("issues", [])
        features.suggestions = llm_result.get("suggestions", [])

        return features

    def to_vector(self) -> List:
        """转换为特征向量"""
        data = asdict(self)
        for key, value in data.items():
            if isinstance(value, str):
                if key == "title_type":
                    data[key] = 0
                elif key == "tag_competition_level":
                    data[key] = {"low": 0, "medium": 1, "high": 2}.get(value, 1)
                elif key == "content_quality_tier":
                    data[key] = {"S": 5, "A": 4, "B": 3, "C": 2, "D": 1}.get(value, 2)
        return list(data.values())


# ============================================================
# 第三层：CV封面特征
# ============================================================

@dataclass
class CoverVisionFeatures:
    """CV模型分析的封面特征 (10+维)"""

    cover_aspect_ratio: float = 0.0
    cover_text_ratio: float = 0.0
    cover_brightness: float = 0.5
    cover_contrast: float = 0.5
    cover_saturation: float = 0.5
    cover_has_text: bool = False

    cover_main_position: str = "unknown"
    cover_face_detected: bool = False
    cover_face_count: int = 0
    cover_has_comparison: bool = False

    cover_quality_score: float = 0.5
    cover_attraction_score: float = 0.5
    cover_authenticity_score: float = 0.5

    @classmethod
    def from_cv_response(cls, cv_result: Dict) -> "CoverVisionFeatures":
        """从CV响应创建特征"""
        features = cls()

        features.cover_aspect_ratio = cv_result.get("aspect_ratio", 0)
        features.cover_text_ratio = cv_result.get("text_ratio", 0)
        features.cover_brightness = cv_result.get("brightness", 0.5)
        features.cover_contrast = cv_result.get("contrast", 0.5)
        features.cover_saturation = cv_result.get("saturation", 0.5)
        features.cover_has_text = cv_result.get("has_text", False)

        features.cover_main_position = cv_result.get("main_position", "unknown")
        features.cover_face_detected = cv_result.get("face_detected", False)
        features.cover_face_count = cv_result.get("face_count", 0)
        features.cover_has_comparison = cv_result.get("has_comparison", False)

        features.cover_quality_score = cv_result.get("quality_score", 0.5)
        features.cover_attraction_score = cv_result.get("attraction_score", 0.5)
        features.cover_authenticity_score = cv_result.get("authenticity_score", 0.5)

        return features

    def to_vector(self) -> List:
        """转换为特征向量"""
        data = asdict(self)
        for key, value in data.items():
            if isinstance(value, bool):
                data[key] = 1 if value else 0
            elif isinstance(value, str):
                if key == "cover_main_position":
                    data[key] = {"top": 0, "middle": 1, "bottom": 2}.get(value, 1)
        return list(data.values())


# ============================================================
# 账号诊断特征
# ============================================================

@dataclass
class AccountDiagnosisFeatures:
    """账号诊断特征 (30+维)"""

    account_score: float = 0.0
    content_quality_score: float = 0.0
    growth_potential_score: float = 0.0
    commercial_value_score: float = 0.0

    account_health: str = "good"
    content_consistency: float = 0.0
    vertical_depth: float = 0.0
    update_stability: float = 0.0

    fan_growth_trend: str = "stable"
    viral_rate: float = 0.0
    avg_growth_per_note: float = 0.0

    avg_engagement_per_note: float = 0.0
    fan_interaction_rate: float = 0.0
    engagement_depth: str = "medium"

    cost_effectiveness: float = 0.0
    brand_fit_score: float = 0.0
    conversion_potential: float = 0.0

    @classmethod
    def from_api_and_analysis(
        cls,
        api_data: Dict,
        analysis_result: Optional[Dict] = None
    ) -> "AccountDiagnosisFeatures":
        """从API和分析结果创建特征"""
        features = cls()
        api_data = api_data or {}
        analysis_result = analysis_result or {}

        features.account_score = analysis_result.get("account_score", 50)
        features.content_quality_score = analysis_result.get("content_quality_score", 50)
        features.growth_potential_score = analysis_result.get("growth_potential_score", 50)
        features.commercial_value_score = analysis_result.get("commercial_value_score", 50)

        follower_growth = api_data.get("follower_growth_30d", 0) or 0
        if follower_growth > 0.1:
            features.fan_growth_trend = "rising"
            features.account_health = "excellent"
        elif follower_growth > 0:
            features.fan_growth_trend = "stable"
            features.account_health = "good"
        else:
            features.fan_growth_trend = "declining"
            features.account_health = "warning"

        features.content_consistency = api_data.get("content_consistency", 0.5)
        features.vertical_depth = api_data.get("vertical_depth", 0.5)
        features.update_stability = api_data.get("update_stability", 0.5)

        features.viral_rate = api_data.get("viral_rate", 0)
        notes_count = api_data.get("notes_count", 1) or 1
        features.avg_growth_per_note = (api_data.get("follower_growth_30d", 0) or 0) / notes_count

        features.avg_engagement_per_note = api_data.get("avg_engagement", 0) or 0
        followers = api_data.get("follower_count", 1) or 1
        features.fan_interaction_rate = (api_data.get("avg_engagement", 0) or 0) / followers

        features.cost_effectiveness = api_data.get("cost_effectiveness", 0.5)
        features.brand_fit_score = api_data.get("brand_fit_score", 0.5)
        features.conversion_potential = api_data.get("conversion_potential", 0.5)

        return features

    def to_vector(self) -> List:
        """转换为特征向量"""
        data = asdict(self)
        for key, value in data.items():
            if isinstance(value, str):
                if key == "account_health":
                    data[key] = {"excellent": 4, "good": 3, "fair": 2, "warning": 1}.get(value, 2)
                elif key == "fan_growth_trend":
                    data[key] = {"rising": 2, "stable": 1, "declining": 0}.get(value, 1)
                elif key == "engagement_depth":
                    data[key] = {"high": 2, "medium": 1, "shallow": 0}.get(value, 1)
        return list(data.values())


# ============================================================
# 基础文本特征（供本地快速分析）
# ============================================================

@dataclass
class TextFeatures:
    """文本基础特征"""

    title_length: int = 0
    title_word_count: int = 0
    content_length: int = 0
    content_word_count: int = 0
    image_count: int = 0
    tag_count: int = 0

    has_emoji_in_title: bool = False
    emoji_count: int = 0
    has_number_in_title: bool = False
    has_question: bool = False
    has_call_to_action: bool = False
    paragraph_count: int = 0
    has_list_format: bool = False

    title_sentiment: float = 0.0
    content_sentiment: float = 0.0

    @classmethod
    def extract_from_text(cls, title: str, content: str, images: List, tags: List) -> "TextFeatures":
        """从文本中提取基础特征"""
        features = cls()

        features.title_length = len(title)
        features.title_word_count = len(cls._tokenize(title))
        features.content_length = len(content) if content else 0
        features.content_word_count = len(cls._tokenize(content)) if content else 0
        features.image_count = len(images) if images else 0
        features.tag_count = len(tags) if tags else 0

        features.has_emoji_in_title = bool(re.search(r'[\U00010000-\U0010ffff]', title))
        features.emoji_count = len(re.findall(r'[\U00010000-\U0010ffff]', (title or "") + (content or "")))
        features.has_number_in_title = bool(re.search(r'\d', title))
        features.has_question = '?' in (content or "") or '？' in (content or "")
        features.has_call_to_action = any(cta in (content or "") for cta in ['收藏', '点赞', '关注', '评论'])

        paragraphs = [p for p in (content or "").split('\n') if p.strip()]
        features.paragraph_count = len(paragraphs)
        features.has_list_format = bool(re.search(r'^\d+[.、]|\n\d+[.、]', content or ""))

        features.title_sentiment = cls._analyze_sentiment(title)
        features.content_sentiment = cls._analyze_sentiment(content or "")

        return features

    @staticmethod
    def _analyze_sentiment(text: str) -> float:
        """简单情感分析"""
        positive = ['好', '棒', '赞', '喜欢', '美', '香', '推荐', '爱', '绝']
        negative = ['差', '烂', '糟', '讨厌', '丑', '难吃']

        text_lower = text
        pos = sum(1 for w in positive if w in text_lower)
        neg = sum(1 for w in negative if w in text_lower)

        if pos + neg == 0:
            return 0.0
        return (pos - neg) / (pos + neg)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        if not text:
            return []
        if jieba is not None:
            return jieba.lcut(text)
        return [token for token in re.split(r"\s+", text.strip()) if token] or list(text)

    def to_vector(self) -> List:
        """转换为特征向量"""
        return list(asdict(self).values())


# ============================================================
# 特征提取器主类
# ============================================================

class FeatureExtractor:
    """
    综合特征提取器
    整合三层特征：API数据 + LLM分析 + CV封面
    """

    def __init__(self):
        self.text_extractor = TextFeatures

    def extract_api_features(self, api_data: Dict) -> APIDataFeatures:
        """提取API特征"""
        return APIDataFeatures.from_api_response(api_data)

    def extract_llm_features(self, llm_result: Dict) -> LLMAnalysisFeatures:
        """提取LLM分析特征"""
        return LLMAnalysisFeatures.from_llm_response(llm_result)

    def extract_cv_features(self, cv_result: Dict) -> CoverVisionFeatures:
        """提取CV封面特征"""
        return CoverVisionFeatures.from_cv_response(cv_result)

    def extract_text_features(
        self, title: str, content: str, images: List, tags: List
    ) -> TextFeatures:
        """提取文本基础特征"""
        return self.text_extractor.extract_from_text(title, content, images, tags)

    def extract_account_features(
        self, api_data: Dict, analysis_result: Optional[Dict] = None
    ) -> AccountDiagnosisFeatures:
        """提取账号诊断特征"""
        return AccountDiagnosisFeatures.from_api_and_analysis(api_data, analysis_result)

    def merge_all_features(
        self,
        api_data: Optional[Dict] = None,
        llm_result: Optional[Dict] = None,
        cv_result: Optional[Dict] = None,
        text_data: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        合并所有特征
        返回完整特征字典
        """
        features = {}

        if api_data:
            api_features = self.extract_api_features(api_data)
            features["api"] = asdict(api_features)

        if llm_result:
            llm_features = self.extract_llm_features(llm_result)
            features["llm"] = asdict(llm_features)

        if cv_result:
            cv_features = self.extract_cv_features(cv_result)
            features["cv"] = asdict(cv_features)

        if text_data:
            text_features = self.extract_text_features(
                text_data.get("title", ""),
                text_data.get("content", ""),
                text_data.get("images", []),
                text_data.get("tags", [])
            )
            features["text"] = asdict(text_features)

        features["summary"] = self._calculate_summary(features)

        return features

    def _calculate_summary(self, features: Dict) -> Dict:
        """计算综合评分"""
        summary = {
            "total_features": 0,
            "api_features_count": 0,
            "llm_features_count": 0,
            "cv_features_count": 0,
            "text_features_count": 0,
        }

        if "api" in features:
            summary["api_features_count"] = len(features["api"])
            summary["total_features"] += summary["api_features_count"]

        if "llm" in features:
            summary["llm_features_count"] = len(features["llm"])
            summary["total_features"] += summary["llm_features_count"]

        if "cv" in features:
            summary["cv_features_count"] = len(features["cv"])
            summary["total_features"] += summary["cv_features_count"]

        if "text" in features:
            summary["text_features_count"] = len(features["text"])
            summary["total_features"] += summary["text_features_count"]

        return summary
