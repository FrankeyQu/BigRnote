"""
Feature extraction helpers for note-level scoring.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime

try:
    import jieba
except ImportError:  # pragma: no cover - fallback for lightweight dev environments
    jieba = None


@dataclass
class NoteFeatures:
    title_length: int = 0
    title_word_count: int = 0
    content_length: int = 0
    content_word_count: int = 0
    image_count: int = 0
    video_count: int = 0
    tag_count: int = 0

    has_emoji_in_title: bool = False
    emoji_count: int = 0
    has_number_in_title: bool = False
    has_question: bool = False
    has_call_to_action: bool = False
    paragraph_count: int = 0
    avg_paragraph_length: float = 0.0
    has_list_format: bool = False

    title_sentiment: float = 0.0
    content_sentiment: float = 0.0
    title_emotion: str = "neutral"
    readability_score: float = 0.0

    hook_strength: float = 0.0
    has_number_hook: bool = False
    has_emotion_hook: bool = False
    has_suspense_hook: bool = False
    has_authority_hook: bool = False

    tag_reach_score: float = 0.0
    tag_competition: float = 0.0
    tag_match_score: float = 0.0

    publish_hour: int = 12
    publish_day: int = 1

    cover_brightness: float = 0.5
    cover_contrast: float = 0.5
    cover_saturation: float = 0.5
    cover_has_text: bool = False
    image_aesthetics_score: float = 0.5

    title_content_consistency: float = 0.5
    information_density: float = 0.5
    originality_score: float = 0.5

    category_avg_likes: float = 0.0
    category_avg_collects: float = 0.0
    competitive_score: float = 0.5

    def to_vector(self) -> list:
        return list(asdict(self).values())

    @property
    def feature_names(self) -> list:
        return list(asdict(self).keys())


class FeatureExtractor:
    def __init__(self):
        self.emotion_words = self._load_emotion_words()
        self.stopwords = self._load_stopwords()

    def extract(self, note: dict) -> NoteFeatures:
        features = NoteFeatures()

        title = note.get("title", "") or ""
        content = note.get("content", "") or ""
        tags = note.get("tags", []) or []

        features.title_length = len(title)
        features.title_word_count = len(self._tokenize(title))
        features.content_length = len(content)
        features.content_word_count = len(self._tokenize(content))
        features.image_count = len(note.get("images", []) or [])
        features.video_count = len(note.get("videos", []) or [])
        features.tag_count = len(tags)

        features.has_emoji_in_title = bool(re.search(r"[\U00010000-\U0010ffff]", title))
        features.emoji_count = len(re.findall(r"[\U00010000-\U0010ffff]", title + content))
        features.has_number_in_title = bool(re.search(r"\d", title))
        features.has_question = any(mark in content for mark in ["?", "？"])
        features.has_call_to_action = any(
            cta in content for cta in ["收藏", "点赞", "关注", "评论", "分享", "转发"]
        )

        paragraphs = [paragraph for paragraph in content.splitlines() if paragraph.strip()]
        features.paragraph_count = len(paragraphs)
        features.avg_paragraph_length = (
            features.content_length / max(1, features.paragraph_count)
        )
        features.has_list_format = bool(re.search(r"(^|\n)\d+[.、]", content))

        features.title_sentiment = self._analyze_sentiment(title)
        features.content_sentiment = self._analyze_sentiment(content)
        features.title_emotion = self._classify_emotion(title)
        features.readability_score = self._calc_readability(content)

        features.has_number_hook = bool(re.search(r"\d+", title))
        features.has_emotion_hook = any(
            word in title for word in ["绝了", "太", "真的", "爆炸", "疯狂"]
        )
        features.has_suspense_hook = any(
            word in title for word in ["没想到", "竟然", "居然", "原来", "秘密"]
        )
        features.has_authority_hook = any(
            word in title for word in ["专家", "教你", "必看", "揭秘", "首富"]
        )
        features.hook_strength = self._calc_hook_strength(features)

        features.tag_reach_score = self._average_tag_metric(tags, "reach")
        features.tag_competition = self._average_tag_metric(tags, "competition")
        features.tag_match_score = self._average_tag_metric(tags, "match_score")

        published_at = note.get("published_at")
        if published_at:
            published_dt = self._to_datetime(published_at)
            if published_dt:
                features.publish_hour = published_dt.hour
                features.publish_day = published_dt.weekday() + 1

        return features

    def _average_tag_metric(self, tags: list, key: str) -> float:
        if not tags:
            return 0.0
        values = [tag.get(key, 0.0) for tag in tags if isinstance(tag, dict)]
        if not values:
            return 0.0
        return float(sum(values) / len(values))

    def _tokenize(self, text: str) -> list[str]:
        if not text:
            return []
        if jieba is not None:
            return jieba.lcut(text)
        return [token for token in re.split(r"\s+", text.strip()) if token] or list(text)

    def _to_datetime(self, value) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    def _analyze_sentiment(self, text: str) -> float:
        positive_words = self.emotion_words["positive"]
        negative_words = self.emotion_words["negative"]

        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)

        total = pos_count + neg_count
        if total == 0:
            return 0.0

        return (pos_count - neg_count) / total

    def _classify_emotion(self, text: str) -> str:
        sentiment = self._analyze_sentiment(text)
        if sentiment > 0.3:
            return "positive"
        if sentiment < -0.3:
            return "negative"
        return "neutral"

    def _calc_readability(self, content: str) -> float:
        if not content:
            return 0.5

        sentence_count = sum(content.count(mark) for mark in ["。", "！", "？", ".", "!", "?"])
        avg_sentence_len = len(content) / max(1, sentence_count)
        if avg_sentence_len < 30:
            return 0.8
        if avg_sentence_len < 50:
            return 0.6
        if avg_sentence_len < 80:
            return 0.4
        return 0.2

    def _calc_hook_strength(self, features: NoteFeatures) -> float:
        score = 0.0
        score += 0.25 if features.has_number_hook else 0.0
        score += 0.25 if features.has_emotion_hook else 0.0
        score += 0.25 if features.has_suspense_hook else 0.0
        score += 0.25 if features.has_authority_hook else 0.0
        return min(score, 1.0)

    def _load_emotion_words(self) -> dict:
        return {
            "positive": ["好", "棒", "赞", "喜欢", "美", "香", "好吃", "推荐", "爱"],
            "negative": ["差", "烂", "糟", "讨厌", "坑", "难吃", "不推荐", "恨"],
        }

    def _load_stopwords(self) -> set:
        return {"的", "了", "是", "在", "和", "有", "我", "这", "就", "不", "也", "都"}
