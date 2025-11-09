"""
Database operations and session management.
Provides high-level interface for storing and retrieving engagement data.
"""

from sqlalchemy import create_engine, desc, func
from sqlalchemy.orm import sessionmaker, Session
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from pathlib import Path

from .models import Base, Post, EngagementMetric, CollectionRun, MemberProfile


class DatabaseManager:
    """Manage database operations for LinkedIn engagement data"""

    def __init__(self, db_path: str = "data/engagement.db", echo: bool = False):
        """
        Initialize database manager

        Args:
            db_path: Path to SQLite database file
            echo: Enable SQL query logging
        """
        # Ensure directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        # Create engine
        self.engine = create_engine(f'sqlite:///{db_path}', echo=echo)

        # Create tables
        Base.metadata.create_all(self.engine)

        # Create session factory
        self.SessionLocal = sessionmaker(bind=self.engine)

    def get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()

    # Post operations
    def save_post(self, post_data: Dict) -> Post:
        """
        Save or update a post

        Args:
            post_data: Dictionary containing post information

        Returns:
            Post object
        """
        session = self.get_session()
        try:
            # Check if post already exists
            post = session.query(Post).filter_by(post_urn=post_data['urn']).first()

            if post:
                # Update existing post
                post.content = post_data.get('content', post.content)
                post.post_type = post_data.get('post_type', post.post_type)
                post.visibility = post_data.get('visibility', post.visibility)
                post.updated_at = datetime.now()
            else:
                # Create new post
                post = Post(
                    post_id=post_data['id'],
                    post_urn=post_data['urn'],
                    author_urn=post_data['author'],
                    created_at=datetime.fromisoformat(post_data['created_at']),
                    content=post_data.get('content', ''),
                    post_type=post_data.get('post_type', 'TEXT'),
                    visibility=post_data.get('visibility', 'PUBLIC')
                )
                session.add(post)

            session.commit()
            session.refresh(post)
            return post

        finally:
            session.close()

    def save_metric(self, post_urn: str, metric_type: str, count: int, date: datetime = None) -> EngagementMetric:
        """
        Save an engagement metric

        Args:
            post_urn: URN of the post
            metric_type: Type of metric (IMPRESSION, REACTION, etc.)
            count: Metric count
            date: Date for the metric (default: now)

        Returns:
            EngagementMetric object
        """
        session = self.get_session()
        try:
            # Find post
            post = session.query(Post).filter_by(post_urn=post_urn).first()
            if not post:
                raise ValueError(f"Post not found: {post_urn}")

            # Check if metric exists for this date
            metric_date = date or datetime.now()
            metric = session.query(EngagementMetric).filter_by(
                post_id=post.id,
                metric_type=metric_type,
                date=metric_date
            ).first()

            if metric:
                # Update existing metric
                metric.count = count
                metric.collected_at = datetime.now()
            else:
                # Create new metric
                metric = EngagementMetric(
                    post_id=post.id,
                    metric_type=metric_type,
                    count=count,
                    date=metric_date
                )
                session.add(metric)

            session.commit()
            session.refresh(metric)
            return metric

        finally:
            session.close()

    def get_post_by_urn(self, post_urn: str) -> Optional[Post]:
        """Get post by URN"""
        session = self.get_session()
        try:
            return session.query(Post).filter_by(post_urn=post_urn).first()
        finally:
            session.close()

    def get_all_posts(self, limit: Optional[int] = None, order_by_date: bool = True) -> List[Post]:
        """
        Get all posts

        Args:
            limit: Maximum number of posts to return
            order_by_date: Sort by created_at descending

        Returns:
            List of Post objects
        """
        session = self.get_session()
        try:
            query = session.query(Post)

            if order_by_date:
                query = query.order_by(desc(Post.created_at))

            if limit:
                query = query.limit(limit)

            return query.all()

        finally:
            session.close()

    def get_posts_in_date_range(self, start_date: datetime, end_date: datetime) -> List[Post]:
        """Get posts within a date range"""
        session = self.get_session()
        try:
            return session.query(Post).filter(
                Post.created_at >= start_date,
                Post.created_at <= end_date
            ).order_by(desc(Post.created_at)).all()

        finally:
            session.close()

    def get_post_metrics(self, post_urn: str) -> Dict[str, int]:
        """
        Get latest metrics for a post

        Args:
            post_urn: Post URN

        Returns:
            Dictionary mapping metric types to counts
        """
        session = self.get_session()
        try:
            post = session.query(Post).filter_by(post_urn=post_urn).first()
            if not post:
                return {}

            # Get latest metric for each type
            metrics = {}
            for metric_type in ['IMPRESSION', 'MEMBERS_REACHED', 'REACTION', 'COMMENT', 'RESHARE']:
                latest = session.query(EngagementMetric).filter_by(
                    post_id=post.id,
                    metric_type=metric_type
                ).order_by(desc(EngagementMetric.collected_at)).first()

                if latest:
                    metrics[metric_type] = latest.count

            return metrics

        finally:
            session.close()

    # Analytics queries
    def get_top_posts_by_metric(self, metric_type: str, limit: int = 10) -> List[Dict]:
        """
        Get top performing posts by a specific metric

        Args:
            metric_type: Metric to sort by
            limit: Number of posts to return

        Returns:
            List of dictionaries with post and metric data
        """
        session = self.get_session()
        try:
            # Subquery to get latest metric for each post
            subq = session.query(
                EngagementMetric.post_id,
                func.max(EngagementMetric.count).label('max_count')
            ).filter_by(
                metric_type=metric_type
            ).group_by(
                EngagementMetric.post_id
            ).subquery()

            # Join with posts
            results = session.query(
                Post, subq.c.max_count
            ).join(
                subq, Post.id == subq.c.post_id
            ).order_by(
                desc(subq.c.max_count)
            ).limit(limit).all()

            return [
                {
                    'post': post,
                    'count': count,
                    'post_urn': post.post_urn,
                    'content': post.content[:100] + '...' if len(post.content) > 100 else post.content,
                    'created_at': post.created_at,
                    'post_type': post.post_type
                }
                for post, count in results
            ]

        finally:
            session.close()

    def get_engagement_summary(self, days: int = 30) -> Dict:
        """
        Get engagement summary for recent posts

        Args:
            days: Number of days to look back

        Returns:
            Dictionary with summary statistics
        """
        session = self.get_session()
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            # Get posts in range
            posts = session.query(Post).filter(Post.created_at >= cutoff_date).all()

            summary = {
                'total_posts': len(posts),
                'date_range_days': days,
                'metrics': {}
            }

            # Aggregate metrics
            for metric_type in ['IMPRESSION', 'MEMBERS_REACHED', 'REACTION', 'COMMENT', 'RESHARE']:
                total = session.query(
                    func.sum(EngagementMetric.count)
                ).join(Post).filter(
                    Post.created_at >= cutoff_date,
                    EngagementMetric.metric_type == metric_type
                ).scalar() or 0

                summary['metrics'][metric_type] = total

            # Calculate engagement rate
            if summary['metrics'].get('IMPRESSION', 0) > 0:
                total_engagement = (
                    summary['metrics'].get('REACTION', 0) +
                    summary['metrics'].get('COMMENT', 0) +
                    summary['metrics'].get('RESHARE', 0)
                )
                summary['engagement_rate'] = total_engagement / summary['metrics']['IMPRESSION']
            else:
                summary['engagement_rate'] = 0.0

            return summary

        finally:
            session.close()

    # Collection run tracking
    def create_collection_run(self, run_type: str = 'manual') -> CollectionRun:
        """Create a new collection run record"""
        session = self.get_session()
        try:
            run = CollectionRun(
                run_type=run_type,
                status='running',
                start_time=datetime.now()
            )
            session.add(run)
            session.commit()
            session.refresh(run)
            return run

        finally:
            session.close()

    def complete_collection_run(
        self,
        run_id: int,
        posts_collected: int,
        metrics_collected: int,
        status: str = 'success',
        error_message: str = None
    ):
        """Complete a collection run"""
        session = self.get_session()
        try:
            run = session.query(CollectionRun).get(run_id)
            if run:
                run.end_time = datetime.now()
                run.posts_collected = posts_collected
                run.metrics_collected = metrics_collected
                run.status = status
                run.error_message = error_message

                if run.start_time and run.end_time:
                    run.duration_seconds = (run.end_time - run.start_time).total_seconds()

                session.commit()

        finally:
            session.close()

    # Member profile operations
    def save_member_profile(self, profile_data: Dict) -> MemberProfile:
        """Save or update member profile"""
        session = self.get_session()
        try:
            profile = session.query(MemberProfile).filter_by(
                member_urn=profile_data['urn']
            ).first()

            if profile:
                # Update existing
                profile.first_name = profile_data.get('firstName', profile.first_name)
                profile.last_name = profile_data.get('lastName', profile.last_name)
                profile.headline = profile_data.get('headline', profile.headline)
                profile.profile_url = profile_data.get('profileUrl', profile.profile_url)
                profile.updated_at = datetime.now()
            else:
                # Create new
                profile = MemberProfile(
                    member_urn=profile_data['urn'],
                    member_id=profile_data.get('id'),
                    first_name=profile_data.get('firstName'),
                    last_name=profile_data.get('lastName'),
                    headline=profile_data.get('headline'),
                    profile_url=profile_data.get('profileUrl')
                )
                session.add(profile)

            session.commit()
            session.refresh(profile)
            return profile

        finally:
            session.close()
