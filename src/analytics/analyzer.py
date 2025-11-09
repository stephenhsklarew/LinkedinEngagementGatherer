"""
Analytics analyzer - compute insights from engagement data.
"""

from typing import Dict, List
from datetime import datetime, timedelta
import logging

from ..storage.database import DatabaseManager


logger = logging.getLogger(__name__)


class EngagementAnalyzer:
    """Analyze LinkedIn engagement data"""

    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize analyzer

        Args:
            db_manager: Database manager
        """
        self.db_manager = db_manager

    def calculate_engagement_rate(self, impressions: int, reactions: int, comments: int, reshares: int) -> float:
        """
        Calculate engagement rate

        Formula: (reactions + comments + reshares) / impressions
        """
        if impressions == 0:
            return 0.0

        total_engagement = reactions + comments + reshares
        return total_engagement / impressions

    def get_top_performing_posts(self, metric: str = 'IMPRESSION', limit: int = 10) -> List[Dict]:
        """
        Get top performing posts by a specific metric

        Args:
            metric: Metric to rank by (IMPRESSION, REACTION, etc.)
            limit: Number of posts to return

        Returns:
            List of post dictionaries with metrics
        """
        logger.info(f"Analyzing top {limit} posts by {metric}")

        top_posts = self.db_manager.get_top_posts_by_metric(metric, limit)

        # Enrich with additional metrics and calculations
        for post_data in top_posts:
            post_urn = post_data['post_urn']
            metrics = self.db_manager.get_post_metrics(post_urn)

            post_data['metrics'] = metrics

            # Calculate engagement rate
            impressions = metrics.get('IMPRESSION', 0)
            reactions = metrics.get('REACTION', 0)
            comments = metrics.get('COMMENT', 0)
            reshares = metrics.get('RESHARE', 0)

            post_data['engagement_rate'] = self.calculate_engagement_rate(
                impressions, reactions, comments, reshares
            )

        return top_posts

    def get_summary_statistics(self, days: int = 30) -> Dict:
        """
        Get summary statistics for a time period

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with summary stats
        """
        logger.info(f"Generating summary statistics for last {days} days")

        summary = self.db_manager.get_engagement_summary(days)

        # Add calculated metrics
        metrics = summary['metrics']

        # Average per post
        if summary['total_posts'] > 0:
            summary['avg_per_post'] = {
                metric_type: count / summary['total_posts']
                for metric_type, count in metrics.items()
            }
        else:
            summary['avg_per_post'] = {}

        # Engagement breakdown
        total_engagement = (
            metrics.get('REACTION', 0) +
            metrics.get('COMMENT', 0) +
            metrics.get('RESHARE', 0)
        )

        if total_engagement > 0:
            summary['engagement_breakdown'] = {
                'reactions': metrics.get('REACTION', 0) / total_engagement,
                'comments': metrics.get('COMMENT', 0) / total_engagement,
                'reshares': metrics.get('RESHARE', 0) / total_engagement
            }
        else:
            summary['engagement_breakdown'] = {
                'reactions': 0.0,
                'comments': 0.0,
                'reshares': 0.0
            }

        return summary

    def analyze_post_types(self, days: int = 30) -> Dict:
        """
        Analyze performance by post type

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with post type analysis
        """
        logger.info("Analyzing post type performance")

        cutoff_date = datetime.now() - timedelta(days=days)
        posts = self.db_manager.get_posts_in_date_range(cutoff_date, datetime.now())

        # Group by post type
        type_stats = {}

        for post in posts:
            post_type = post.post_type or 'UNKNOWN'

            if post_type not in type_stats:
                type_stats[post_type] = {
                    'count': 0,
                    'total_impressions': 0,
                    'total_reactions': 0,
                    'total_comments': 0,
                    'total_reshares': 0
                }

            type_stats[post_type]['count'] += 1

            # Get metrics for this post
            metrics = self.db_manager.get_post_metrics(post.post_urn)

            type_stats[post_type]['total_impressions'] += metrics.get('IMPRESSION', 0)
            type_stats[post_type]['total_reactions'] += metrics.get('REACTION', 0)
            type_stats[post_type]['total_comments'] += metrics.get('COMMENT', 0)
            type_stats[post_type]['total_reshares'] += metrics.get('RESHARE', 0)

        # Calculate averages and engagement rates
        for post_type, stats in type_stats.items():
            count = stats['count']
            if count > 0:
                stats['avg_impressions'] = stats['total_impressions'] / count
                stats['avg_reactions'] = stats['total_reactions'] / count
                stats['avg_comments'] = stats['total_comments'] / count
                stats['avg_reshares'] = stats['total_reshares'] / count

                stats['engagement_rate'] = self.calculate_engagement_rate(
                    stats['total_impressions'],
                    stats['total_reactions'],
                    stats['total_comments'],
                    stats['total_reshares']
                )

        return type_stats

    def identify_successful_posts(
        self,
        impression_threshold: int = 1000,
        engagement_rate_threshold: float = 0.05
    ) -> List[Dict]:
        """
        Identify successful posts based on thresholds

        Args:
            impression_threshold: Minimum impressions to be considered successful
            engagement_rate_threshold: Minimum engagement rate

        Returns:
            List of successful posts
        """
        logger.info("Identifying successful posts")

        all_posts = self.db_manager.get_all_posts()
        successful_posts = []

        for post in all_posts:
            metrics = self.db_manager.get_post_metrics(post.post_urn)

            impressions = metrics.get('IMPRESSION', 0)
            reactions = metrics.get('REACTION', 0)
            comments = metrics.get('COMMENT', 0)
            reshares = metrics.get('RESHARE', 0)

            engagement_rate = self.calculate_engagement_rate(
                impressions, reactions, comments, reshares
            )

            if impressions >= impression_threshold and engagement_rate >= engagement_rate_threshold:
                successful_posts.append({
                    'post': post,
                    'metrics': metrics,
                    'engagement_rate': engagement_rate,
                    'post_urn': post.post_urn,
                    'content': post.content[:100] + '...' if len(post.content) > 100 else post.content,
                    'created_at': post.created_at,
                    'post_type': post.post_type
                })

        # Sort by engagement rate
        successful_posts.sort(key=lambda x: x['engagement_rate'], reverse=True)

        logger.info(f"Found {len(successful_posts)} successful posts")
        return successful_posts

    def get_engagement_trends(self, days: int = 90, interval_days: int = 7) -> List[Dict]:
        """
        Get engagement trends over time

        Args:
            days: Total days to analyze
            interval_days: Size of each interval

        Returns:
            List of time intervals with metrics
        """
        logger.info(f"Analyzing engagement trends over {days} days")

        trends = []
        num_intervals = days // interval_days

        for i in range(num_intervals):
            end_date = datetime.now() - timedelta(days=i * interval_days)
            start_date = end_date - timedelta(days=interval_days)

            posts = self.db_manager.get_posts_in_date_range(start_date, end_date)

            interval_metrics = {
                'start_date': start_date,
                'end_date': end_date,
                'post_count': len(posts),
                'total_impressions': 0,
                'total_reactions': 0,
                'total_comments': 0,
                'total_reshares': 0
            }

            for post in posts:
                metrics = self.db_manager.get_post_metrics(post.post_urn)
                interval_metrics['total_impressions'] += metrics.get('IMPRESSION', 0)
                interval_metrics['total_reactions'] += metrics.get('REACTION', 0)
                interval_metrics['total_comments'] += metrics.get('COMMENT', 0)
                interval_metrics['total_reshares'] += metrics.get('RESHARE', 0)

            # Calculate engagement rate for interval
            interval_metrics['engagement_rate'] = self.calculate_engagement_rate(
                interval_metrics['total_impressions'],
                interval_metrics['total_reactions'],
                interval_metrics['total_comments'],
                interval_metrics['total_reshares']
            )

            trends.append(interval_metrics)

        return trends
