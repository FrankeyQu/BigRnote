from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Float, Text, DateTime, Boolean, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    diagnoses: Mapped[list["Diagnosis"]] = relationship(back_populates="user")
    tracked_accounts: Mapped[list["TrackedAccount"]] = relationship(back_populates="user")


class Account(Base):
    __tablename__ = "accounts"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)  # xhs, dy, bilibili, weibo
    account_id: Mapped[str] = mapped_column(String(100), nullable=False)
    nickname: Mapped[str] = mapped_column(String(100))
    avatar_url: Mapped[Optional[str]] = mapped_column(Text)
    bio: Mapped[Optional[str]] = mapped_column(Text)
    followers_count: Mapped[int] = mapped_column(Integer, default=0)
    following_count: Mapped[int] = mapped_column(Integer, default=0)
    posts_count: Mapped[int] = mapped_column(Integer, default=0)
    total_likes: Mapped[int] = mapped_column(Integer, default=0)
    avg_engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    category: Mapped[Optional[str]] = mapped_column(String(50))
    tags: Mapped[Optional[str]] = mapped_column(JSON)
    follower_growth_rate: Mapped[Optional[float]] = mapped_column(Float)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)
    
    __table_args__ = (
        Index('idx_account_platform_id', 'platform', 'account_id'),
    )
    
    notes: Mapped[list["Note"]] = relationship(back_populates="account")


class Note(Base):
    __tablename__ = "notes"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("accounts.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)
    note_id: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(Text)
    content: Mapped[Optional[str]] = mapped_column(Text)
    cover_url: Mapped[Optional[str]] = mapped_column(Text)
    image_urls: Mapped[Optional[list]] = mapped_column(JSON)
    video_url: Mapped[Optional[str]] = mapped_column(Text)
    tags: Mapped[Optional[list]] = mapped_column(JSON)
    category: Mapped[Optional[str]] = mapped_column(String(50))
    
    likes_count: Mapped[int] = mapped_column(Integer, default=0)
    collects_count: Mapped[int] = mapped_column(Integer, default=0)
    comments_count: Mapped[int] = mapped_column(Integer, default=0)
    shares_count: Mapped[int] = mapped_column(Integer, default=0)
    engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)
    
    __table_args__ = (
        Index('idx_note_platform_id', 'platform', 'note_id'),
    )
    
    account: Mapped["Account"] = relationship(back_populates="notes")
    diagnosis: Mapped[Optional["NoteDiagnosis"]] = relationship(back_populates="note", uselist=False)


class Diagnosis(Base):
    __tablename__ = "diagnoses"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    diagnosis_type: Mapped[str] = mapped_column(String(20), nullable=False)  # account, note, competitor, trend
    target_id: Mapped[Optional[str]] = mapped_column(String(100))
    target_platform: Mapped[Optional[str]] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    overall_score: Mapped[Optional[float]] = mapped_column(Float)
    grade: Mapped[Optional[str]] = mapped_column(String(10))
    radar_data: Mapped[Optional[dict]] = mapped_column(JSON)
    issues: Mapped[Optional[list]] = mapped_column(JSON)
    suggestions: Mapped[Optional[list]] = mapped_column(JSON)
    raw_result: Mapped[Optional[dict]] = mapped_column(JSON)
    processing_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    user: Mapped["User"] = relationship(back_populates="diagnoses")
    note_diagnosis: Mapped[Optional["NoteDiagnosis"]] = relationship(back_populates="diagnosis", uselist=False)


class NoteDiagnosis(Base):
    __tablename__ = "note_diagnoses"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    diagnosis_id: Mapped[int] = mapped_column(Integer, ForeignKey("diagnoses.id"), nullable=False)
    note_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("notes.id"))
    
    # Title Analysis
    title_score: Mapped[Optional[float]] = mapped_column(Float)
    title_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    title_keywords: Mapped[Optional[list]] = mapped_column(JSON)
    
    # Cover Analysis
    cover_score: Mapped[Optional[float]] = mapped_column(Float)
    cover_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    
    # Content Analysis
    content_score: Mapped[Optional[float]] = mapped_column(Float)
    content_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    content_structure: Mapped[Optional[dict]] = mapped_column(JSON)
    
    # Tag Strategy
    tag_score: Mapped[Optional[float]] = mapped_column(Float)
    tag_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    recommended_tags: Mapped[Optional[list]] = mapped_column(JSON)
    
    # Engagement Prediction
    predicted_likes: Mapped[Optional[int]] = mapped_column(Integer)
    predicted_collects: Mapped[Optional[int]] = mapped_column(Integer)
    predicted_comments: Mapped[Optional[int]] = mapped_column(Integer)
    prediction_confidence: Mapped[Optional[float]] = mapped_column(Float)
    
    # Optimization
    optimized_title: Mapped[Optional[str]] = mapped_column(Text)
    optimized_content: Mapped[Optional[str]] = mapped_column(Text)
    optimization_explanation: Mapped[Optional[dict]] = mapped_column(JSON)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    diagnosis: Mapped["Diagnosis"] = relationship(back_populates="note_diagnosis")
    note: Mapped[Optional["Note"]] = relationship(back_populates="diagnosis")


class AccountDiagnosis(Base):
    __tablename__ = "account_diagnoses"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    diagnosis_id: Mapped[int] = mapped_column(Integer, ForeignKey("diagnoses.id"), nullable=False)
    account_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("accounts.id"))
    
    # Account Overview
    account_score: Mapped[Optional[float]] = mapped_column(Float)
    content_quality_score: Mapped[Optional[float]] = mapped_column(Float)
    growth_potential_score: Mapped[Optional[float]] = mapped_column(Float)
    fan_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    
    # Detailed Analysis
    content_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    posting_strategy: Mapped[Optional[dict]] = mapped_column(JSON)
    competitor_analysis: Mapped[Optional[dict]] = mapped_column(JSON)
    
    # Recommendations
    recommendations: Mapped[Optional[list]] = mapped_column(JSON)
    action_plan: Mapped[Optional[dict]] = mapped_column(JSON)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TrackedAccount(Base):
    __tablename__ = "tracked_accounts"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("accounts.id"), nullable=False)
    track_interval_hours: Mapped[int] = mapped_column(Integer, default=24)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_track_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    user: Mapped["User"] = relationship(back_populates="tracked_accounts")
    account: Mapped["Account"] = relationship()


class ModelCache(Base):
    __tablename__ = "model_cache"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cache_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(50))
    model_type: Mapped[str] = mapped_column(String(50))
    parameters: Mapped[Optional[dict]] = mapped_column(JSON)
    metrics: Mapped[Optional[dict]] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class UsageLog(Base):
    __tablename__ = "usage_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"))
    endpoint: Mapped[str] = mapped_column(String(100))
    method: Mapped[str] = mapped_column(String(10))
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    processing_time_ms: Mapped[int] = mapped_column(Integer)
    status_code: Mapped[int] = mapped_column(Integer)
    ip_address: Mapped[Optional[str]] = mapped_column(String(50))
    user_agent: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
