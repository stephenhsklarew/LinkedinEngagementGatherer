"""
Metrics collector - retrieves engagement metrics for posts.
"""

from typing import List
from datetime import datetime
import logging

from ..api.base_client import LinkedInAPIClient
from ..storage.database import DatabaseManager
from ..storage.models import Post


logger = logging.getLogger(__name__)


class MetricsCollector:
    """Collect engagement metrics for LinkedIn posts"""

    def __init__(self, api_client: LinkedInAPIClient, db_manager: DatabaseManager):
        """
        Initialize metrics collector

        Args:
            api_client: LinkedIn API client (mock or real)
            db_manager: Database manager for storage
        """
        self.api_client = api_client
        self.db_manager = db_manager

    def collect_post_metrics(self, post_urn: str, metric_types: List[str]) -> int:
        """
        Collect all metrics for a single post

        Args:
            post_urn: Post URN
            metric_types: List of metric types to collect

        Returns:
            Number of metrics collected
        """
        logger.debug(f"Collecting metrics for post: {post_urn}")

        collected_count = 0

        for metric_type in metric_types:
            try:
                # Fetch metric from API
                result = self.api_client.get_post_analytics(
                    post_urn=post_urn,
                    metric_type=metric_type
                )

                if result and 'count' in result:
                    count = result['count']

                    # Save to database
                    self.db_manager.save_metric(
                        post_urn=post_urn,
                        metric_type=metric_type,
                        count=count,
                        date=datetime.now()
                    )

                    logger.debug(f"  {metric_type}: {count}")
                    collected_count += 1

            except Exception as e:
                logger.error(f"Error collecting {metric_type} for {post_urn}: {e}")

        return collected_count

    def collect_metrics_for_posts(self, post_urns: List[str], metric_types: List[str]) -> int:
        """
        Collect metrics for multiple posts

        Args:
            post_urns: List of post URNs
            metric_types: List of metric types to collect

        Returns:
            Total number of metrics collected
        """
        logger.info(f"Collecting {len(metric_types)} metrics for {len(post_urns)} posts...")

        total_collected = 0

        for i, post_urn in enumerate(post_urns, 1):
            logger.debug(f"Processing post {i}/{len(post_urns)}")

            try:
                count = self.collect_post_metrics(post_urn, metric_types)
                total_collected += count

            except Exception as e:
                logger.error(f"Error collecting metrics for post {post_urn}: {e}")

        logger.info(f"Collected {total_collected} total metrics")
        return total_collected

    def collect_metrics_for_all_posts(self, metric_types: List[str], limit: int = None) -> int:
        """
        Collect metrics for all posts in database

        Args:
            metric_types: List of metric types to collect
            limit: Maximum number of posts to process (None for all)

        Returns:
            Total number of metrics collected
        """
        # Get all posts from database
        posts = self.db_manager.get_all_posts(limit=limit)
        post_urns = [post.post_urn for post in posts]

        logger.info(f"Collecting metrics for {len(post_urns)} posts from database")

        return self.collect_metrics_for_posts(post_urns, metric_types)

    def collect_aggregated_metrics(self, metric_types: List[str]) -> dict:
        """
        Collect aggregated metrics across all member posts

        Args:
            metric_types: List of metric types to collect

        Returns:
            Dictionary mapping metric types to counts
        """
        logger.info("Collecting aggregated metrics...")

        aggregated = {}

        for metric_type in metric_types:
            try:
                result = self.api_client.get_aggregated_analytics(
                    metric_type=metric_type
                )

                if result and 'count' in result:
                    aggregated[metric_type] = result['count']
                    logger.info(f"  {metric_type}: {result['count']}")

            except Exception as e:
                logger.error(f"Error collecting aggregated {metric_type}: {e}")

        return aggregated
