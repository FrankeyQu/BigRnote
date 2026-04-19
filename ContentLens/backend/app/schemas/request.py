from pydantic import BaseModel, Field
from typing import Optional, Literal


# ============ Request Schemas ============

class NoteDiagnosisRequest(BaseModel):
    platform: Literal["xhs", "dy", "bilibili", "weibo"] = Field(..., description="内容平台")
    title: str = Field(..., min_length=1, max_length=500, description="笔记标题")
    content: Optional[str] = Field(None, max_length=10000, description="笔记正文")
    cover_url: Optional[str] = Field(None, description="封面图URL")
    image_urls: Optional[list[str]] = Field(default_factory=list, description="图片URL列表")
    tags: Optional[list[str]] = Field(default_factory=list, description="标签列表")
    category: Optional[str] = Field(None, description="内容分类")


class AccountDiagnosisRequest(BaseModel):
    platform: Literal["xhs", "dy", "bilibili", "weibo"] = Field(..., description="内容平台")
    account_id: str = Field(..., description="账号ID或主页链接")


class CompetitorAnalysisRequest(BaseModel):
    platform: Literal["xhs", "dy", "bilibili", "weibo"] = Field(..., description="内容平台")
    my_account_id: str = Field(..., description="我的账号ID")
    competitor_account_ids: list[str] = Field(..., min_length=1, max_length=5, description="竞品账号ID列表")


class TrendAnalysisRequest(BaseModel):
    platform: Literal["xhs", "dy", "bilibili", "weibo"] = Field(..., description="内容平台")
    category: Optional[str] = Field(None, description="分析类目")
    time_range: Literal["7d", "30d", "90d"] = Field("30d", description="时间范围")
    top_n: int = Field(20, ge=5, le=100, description="返回数量")


class BatchDiagnosisRequest(BaseModel):
    notes: list[NoteDiagnosisRequest] = Field(..., min_length=1, max_length=10, description="笔记列表")


class OptimizationRequest(BaseModel):
    platform: Literal["xhs", "dy", "bilibili", "weibo"] = Field(..., description="内容平台")
    original_title: str = Field(..., description="原始标题")
    original_content: Optional[str] = Field(None, description="原始正文")
    optimization_type: Literal["title", "content", "both"] = Field("both", description="优化类型")
    num_variants: int = Field(3, ge=2, le=5, description="生成变体数量")


# ============ Response Schemas ============

class DiagnosisStatus(BaseModel):
    task_id: str
    status: Literal["pending", "processing", "completed", "failed"]
    progress: float = Field(ge=0, le=1)
    message: Optional[str] = None


class TitleAnalysis(BaseModel):
    score: float = Field(ge=0, le=100)
    attractiveness: float = Field(ge=0, le=100)
    keywords: list[str]
    seo_score: float = Field(ge=0, le=100)
    suggestions: list[str]
    hook_score: float = Field(ge=0, le=100)
    emotion_words: list[str]


class CoverAnalysis(BaseModel):
    score: float = Field(ge=0, le=100)
    visual_appeal: float = Field(ge=0, le=100)
    composition: float = Field(ge=0, le=100)
    color_harmony: float = Field(ge=0, le=100)
    text_visibility: float = Field(ge=0, le=100)
    suggestions: list[str]


class ContentAnalysis(BaseModel):
    score: float = Field(ge=0, le=100)
    readability: float = Field(ge=0, le=100)
    structure: float = Field(ge=0, le=100)
    information_density: float = Field(ge=0, le=100)
    emotional_resonance: float = Field(ge=0, le=100)
    suggestions: list[str]


class TagAnalysis(BaseModel):
    score: float = Field(ge=0, le=100)
    hot_tags: list[dict]
    competition_level: str
    recommended_tags: list[str]
    suggestions: list[str]


class EngagementPrediction(BaseModel):
    predicted_likes: int
    predicted_collects: int
    predicted_comments: int
    predicted_shares: int
    confidence: float = Field(ge=0, le=1)
    confidence_level: Literal["high", "medium", "low"]


class NoteDiagnosisResponse(BaseModel):
    task_id: str
    overall_score: float = Field(ge=0, le=100)
    grade: Literal["S", "A", "B", "C", "D"]
    radar_data: dict
    
    title_analysis: TitleAnalysis
    cover_analysis: Optional[CoverAnalysis] = None
    content_analysis: ContentAnalysis
    tag_analysis: TagAnalysis
    engagement_prediction: EngagementPrediction
    
    issues: list[str]
    suggestions: list[str]
    optimized_title: Optional[str] = None
    optimized_content: Optional[str] = None


class AccountOverview(BaseModel):
    account_score: float = Field(ge=0, le=100)
    content_quality_score: float = Field(ge=0, le=100)
    growth_potential_score: float = Field(ge=0, le=100)
    engagement_rate: float
    followers_count: int
    posts_count: int
    avg_likes_per_post: float


class FanAnalysis(BaseModel):
    fan_count: int
    fan_growth_rate: float
    fan_activity_rate: float
    main_interests: list[str]
    demographic: Optional[dict] = None


class ContentPattern(BaseModel):
    main_topics: list[str]
    content_frequency: str
    posting_time_preference: list[str]
    style_tags: list[str]
    unique_selling_points: list[str]


class AccountDiagnosisResponse(BaseModel):
    task_id: str
    overview: AccountOverview
    fan_analysis: FanAnalysis
    content_pattern: ContentPattern
    
    content_analysis: dict
    posting_strategy: dict
    competitor_analysis: Optional[dict] = None
    
    recommendations: list[dict]
    action_plan: list[dict]


class TrendTopic(BaseModel):
    topic: str
    heat_score: float
    growth_rate: float
    related_tags: list[str]
    sample_notes: list[dict]


class TrendAnalysisResponse(BaseModel):
    task_id: str
    time_range: str
    hot_topics: list[TrendTopic]
    emerging_trends: list[TrendTopic]
    best_posting_times: list[dict]


class CompetitorComparison(BaseModel):
    account_name: str
    overall_score: float
    score_diff: float
    strengths: list[str]
    weaknesses: list[str]
    content_gap: list[str]


class CompetitorAnalysisResponse(BaseModel):
    task_id: str
    my_account: dict
    competitors: list[CompetitorComparison]
    overall_recommendations: list[str]


class OptimizationVariant(BaseModel):
    variant: str
    predicted_improvement: float
    explanation: str


class OptimizationResponse(BaseModel):
    task_id: str
    original: str
    variants: list[OptimizationVariant]
    best_option: str
    comparison_chart: Optional[dict] = None


class HealthCheck(BaseModel):
    status: str
    version: str
    database: str
    redis: str
    llm_service: str
