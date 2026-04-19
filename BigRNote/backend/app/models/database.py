"""
数据库模型
"""
from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, DateTime, JSON, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Note(Base):
    __tablename__ = "notes"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    note_id: Mapped[str] = mapped_column(String(64), unique=True)
    platform: Mapped[str] = mapped_column(String(20))
    category: Mapped[str] = mapped_column(String(32), index=True)
    
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    images: Mapped[list] = mapped_column(JSON)
    videos: Mapped[list] = mapped_column(JSON)
    tags: Mapped[list] = mapped_column(JSON)
    
    likes_count: Mapped[int] = mapped_column(Integer, default=0)
    collects_count: Mapped[int] = mapped_column(Integer, default=0)
    comments_count: Mapped[int] = mapped_column(Integer, default=0)
    shares_count: Mapped[int] = mapped_column(Integer, default=0)
    
    author_id: Mapped[str] = mapped_column(String(64))
    published_at: Mapped[datetime] = mapped_column(DateTime)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # 特征
    features: Mapped[dict] = mapped_column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_category_engagement', 'category', 'likes_count'),
    )


class CategoryStats(Base):
    __tablename__ = "category_stats"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(32), unique=True)
    
    avg_likes: Mapped[float] = mapped_column(Float, default=0)
    avg_collects: Mapped[float] = mapped_column(Float, default=0)
    avg_comments: Mapped[float] = mapped_column(Float, default=0)
    
    median_likes: Mapped[float] = mapped_column(Float, default=0)
    viral_threshold: Mapped[float] = mapped_column(Float, default=0)
    
    sample_size: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DiagnosisHistory(Base):
    __tablename__ = "diagnosis_history"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64))
    
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(32))
    
    model_a_score: Mapped[float] = mapped_column(Float)
    agent_scores: Mapped[dict] = mapped_column(JSON)
    final_score: Mapped[float] = mapped_column(Float)
    
    radar_data: Mapped[dict] = mapped_column(JSON)
    recommendations: Mapped[list] = mapped_column(JSON)
    
    processing_time_ms: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
