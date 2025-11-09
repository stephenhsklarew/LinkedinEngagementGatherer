"""
Post collector - retrieves posts from LinkedIn API and stores them.
"""

from typing import List
from datetime import datetime, timedelta
import logging

from ..api.base_client import LinkedInAPIClient
from ..storage.database import DatabaseManager


logger = logging.getLogger(__name__)


class PostCollector:
    """Collect LinkedIn posts and store in database"""

    def __init__(self, api_client: LinkedInAPIClient, db_manager: DatabaseManager):
        """
        Initialize post collector

        Args:
            api_client: LinkedIn API client (mock or real)
            db_manager: Database manager for storage
        """
        self.api_client = api_client
        self.db_manager = db_manager

    def collect_recent_posts(self, author_urn: str, days_back: int = 90) -> List[int]:
        """
        Collect recent posts from LinkedIn

        Args:
            author_urn: Member URN to fetch posts for
            days_back: How many days back to fetch posts

        Returns:
            List of post database IDs
        """
        logger.info(f"Collecting posts from last {days_back} days...")

        post_ids = []
        cutoff_date = datetime.now() - timedelta(days=days_back)

        # Fetch posts with pagination
        start = 0
        batch_size = 50
        total_fetched = 0

        while True:
            try:
                posts = self.api_client.get_member_posts(
                    author_urn=author_urn,
                    start=start,
                    count=batch_size
                )

                if not posts:
                    logger.info(f"No more posts to fetch (fetched {total_fetched} total)")
                    break

                # Filter posts by date
                for post in posts:
                    post_date = datetime.fromisoformat(post['created_at'])

                    # Stop if we've gone past the cutoff date
                    if post_date < cutoff_date:
                        logger.info(f"Reached posts older than {days_back} days")
                        return post_ids

                    # Save post to database
                    try:
                        db_post = self.db_manager.save_post(post)
                        post_ids.append(db_post.id)
                        logger.debug(f"Saved post: {post['id']} from {post_date}")

                    except Exception as e:
                        logger.error(f"Error saving post {post.get('id')}: {e}")

                total_fetched += len(posts)

                # If we got fewer than requested, we're done
                if len(posts) < batch_size:
                    logger.info(f"Fetched all available posts ({total_fetched} total)")
                    break

                # Move to next page
                start += batch_size

            except Exception as e:
                logger.error(f"Error fetching posts: {e}")
                break

        logger.info(f"Collected {len(post_ids)} posts")
        return post_ids

    def collect_all_posts(self, author_urn: str) -> List[int]:
        """
        Collect all available posts (no date limit)

        Args:
            author_urn: Member URN to fetch posts for

        Returns:
            List of post database IDs
        """
        logger.info("Collecting all posts...")

        post_ids = []
        start = 0
        batch_size = 50

        while True:
            try:
                posts = self.api_client.get_member_posts(
                    author_urn=author_urn,
                    start=start,
                    count=batch_size
                )

                if not posts:
                    break

                for post in posts:
                    try:
                        db_post = self.db_manager.save_post(post)
                        post_ids.append(db_post.id)
                        logger.debug(f"Saved post: {post['id']}")

                    except Exception as e:
                        logger.error(f"Error saving post {post.get('id')}: {e}")

                if len(posts) < batch_size:
                    break

                start += batch_size

            except Exception as e:
                logger.error(f"Error fetching posts: {e}")
                break

        logger.info(f"Collected {len(post_ids)} posts")
        return post_ids
