"""
Abstract base class for LinkedIn API clients.
Allows easy switching between mock and real implementations.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime


class LinkedInAPIClient(ABC):
    """Abstract base class for LinkedIn API interactions"""

    @abstractmethod
    def get_member_posts(
        self,
        author_urn: str,
        start: int = 0,
        count: int = 50
    ) -> List[Dict]:
        """
        Retrieve posts by a specific member

        Args:
            author_urn: LinkedIn URN for the member (e.g., "urn:li:person:ABC123")
            start: Starting index for pagination
            count: Number of posts to retrieve

        Returns:
            List of post dictionaries containing post data
        """
        pass

    @abstractmethod
    def get_post_analytics(
        self,
        post_urn: str,
        metric_type: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """
        Retrieve analytics for a specific post

        Args:
            post_urn: LinkedIn URN for the post
            metric_type: Type of metric (IMPRESSION, REACTION, COMMENT, etc.)
            start_date: Start date for analytics (optional)
            end_date: End date for analytics (optional)

        Returns:
            Dictionary containing metric data
        """
        pass

    @abstractmethod
    def get_aggregated_analytics(
        self,
        metric_type: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """
        Retrieve aggregated analytics across all member posts

        Args:
            metric_type: Type of metric (IMPRESSION, REACTION, COMMENT, etc.)
            start_date: Start date for analytics (optional)
            end_date: End date for analytics (optional)

        Returns:
            Dictionary containing aggregated metric data
        """
        pass

    @abstractmethod
    def get_member_info(self) -> Dict:
        """
        Get authenticated member's profile information

        Returns:
            Dictionary containing member profile data
        """
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """
        Test if the API connection is working

        Returns:
            True if connection successful, False otherwise
        """
        pass
