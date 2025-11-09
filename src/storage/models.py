"""
Database models for storing LinkedIn posts and engagement metrics.
Uses SQLAlchemy ORM for database abstraction.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Post(Base):
    """Model for LinkedIn posts"""

    __tablename__ = 'posts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(String(255), unique=True, nullable=False, index=True)
    post_urn = Column(String(255), unique=True, nullable=False)
    author_urn = Column(String(255), nullable=False, index=True)

    created_at = Column(DateTime, nullable=False, index=True)
    collected_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    content = Column(Text)
    post_type = Column(String(50))  # TEXT, IMAGE, VIDEO, ARTICLE, POLL
    visibility = Column(String(50))  # PUBLIC, CONNECTIONS, etc.

    # Relationships
    metrics = relationship('EngagementMetric', back_populates='post', cascade='all, delete-orphan')

    def __repr__(self):
        return f"<Post(id={self.id}, post_id='{self.post_id}', created_at='{self.created_at}')>"


class EngagementMetric(Base):
    """Model for engagement metrics per post"""

    __tablename__ = 'engagement_metrics'

    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(Integer, ForeignKey('posts.id'), nullable=False, index=True)

    metric_type = Column(String(50), nullable=False)  # IMPRESSION, REACTION, COMMENT, RESHARE, MEMBERS_REACHED
    count = Column(Integer, nullable=False, default=0)

    date = Column(DateTime, nullable=False, index=True)
    collected_at = Column(DateTime, default=datetime.now, nullable=False)

    # Relationships
    post = relationship('Post', back_populates='metrics')

    # Composite index for efficient queries
    __table_args__ = (
        Index('idx_post_metric_date', 'post_id', 'metric_type', 'date'),
    )

    def __repr__(self):
        return f"<EngagementMetric(post_id={self.post_id}, type='{self.metric_type}', count={self.count})>"


class CollectionRun(Base):
    """Model for tracking data collection runs"""

    __tablename__ = 'collection_runs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_date = Column(DateTime, default=datetime.now, nullable=False, index=True)
    run_type = Column(String(50))  # 'full', 'incremental', 'manual'

    posts_collected = Column(Integer, default=0)
    metrics_collected = Column(Integer, default=0)

    status = Column(String(50))  # 'success', 'partial', 'failed'
    error_message = Column(Text)

    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration_seconds = Column(Float)

    def __repr__(self):
        return f"<CollectionRun(id={self.id}, date='{self.run_date}', status='{self.status}')>"


class MemberProfile(Base):
    """Model for storing member profile information"""

    __tablename__ = 'member_profile'

    id = Column(Integer, primary_key=True, autoincrement=True)
    member_urn = Column(String(255), unique=True, nullable=False)
    member_id = Column(String(255))

    first_name = Column(String(255))
    last_name = Column(String(255))
    headline = Column(Text)
    profile_url = Column(String(500))

    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<MemberProfile(urn='{self.member_urn}', name='{self.first_name} {self.last_name}')>"
