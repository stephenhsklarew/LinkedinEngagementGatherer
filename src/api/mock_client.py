"""
Mock LinkedIn API client for testing without real API access.
Generates realistic sample data for development and testing.
"""

import random
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from .base_client import LinkedInAPIClient


class MockLinkedInClient(LinkedInAPIClient):
    """Mock implementation of LinkedIn API for testing"""

    def __init__(self, config: Dict):
        """
        Initialize mock client with configuration

        Args:
            config: Configuration dictionary with mock settings
        """
        self.config = config
        self.mock_config = config.get('mock', {})

        # Set random seed for reproducible data
        seed = self.mock_config.get('random_seed', 42)
        random.seed(seed)

        # Generate sample member URN
        self.member_urn = "urn:li:person:MOCK_USER_123"

        # Generate sample posts
        self.sample_posts = self._generate_sample_posts()

    def _generate_sample_posts(self) -> List[Dict]:
        """Generate realistic sample posts"""
        num_posts = self.mock_config.get('sample_posts', 20)
        date_range = self.mock_config.get('date_range_days', 60)

        posts = []
        post_types = ['TEXT', 'IMAGE', 'VIDEO', 'ARTICLE', 'POLL']

        for i in range(num_posts):
            # Random date within range
            days_ago = random.randint(0, date_range)
            created_at = datetime.now() - timedelta(days=days_ago)

            post_id = f"post_{i+1}"
            post_urn = f"urn:li:share:{post_id}_ABC{random.randint(1000, 9999)}"

            # Different content templates based on type
            post_type = random.choice(post_types)
            content_templates = {
                'TEXT': [
                    "Just finished an amazing project on AI and machine learning! 🚀",
                    "Thoughts on the future of technology and innovation...",
                    "Excited to share some insights from my recent work experience",
                    "Leadership lessons I've learned over the years",
                    "The importance of continuous learning in tech"
                ],
                'IMAGE': [
                    "Check out this infographic on industry trends [Image attached]",
                    "Behind the scenes at our latest company event [Photo]",
                    "Data visualization showing incredible growth [Chart]"
                ],
                'VIDEO': [
                    "New video: How we built our scalable infrastructure [Video]",
                    "Quick tips for effective remote collaboration [Video]",
                    "Demo of our latest product features [Video]"
                ],
                'ARTICLE': [
                    "Published a new article on LinkedIn: 'The Future of Work'",
                    "My latest thoughts on digital transformation [Article]",
                    "New blog post: Lessons from building a successful startup"
                ],
                'POLL': [
                    "Poll: What's the biggest challenge in your industry? [Poll]",
                    "Quick question for my network... [Poll with 4 options]"
                ]
            }

            content = random.choice(content_templates.get(post_type, content_templates['TEXT']))

            posts.append({
                'id': post_id,
                'urn': post_urn,
                'author': self.member_urn,
                'created_at': created_at.isoformat(),
                'content': content,
                'post_type': post_type,
                'visibility': 'PUBLIC'
            })

        # Sort by date (newest first)
        posts.sort(key=lambda x: x['created_at'], reverse=True)
        return posts

    def _generate_engagement_metrics(self, post_age_days: int) -> Dict:
        """
        Generate realistic engagement metrics based on post age
        Newer posts tend to have less total engagement
        """
        # Base metrics that decay with age
        if post_age_days < 1:
            impression_range = (100, 500)
            reach_range = (80, 400)
        elif post_age_days < 7:
            impression_range = (500, 3000)
            reach_range = (400, 2500)
        elif post_age_days < 30:
            impression_range = (1000, 5000)
            reach_range = (800, 4000)
        else:
            impression_range = (1500, 8000)
            reach_range = (1200, 6500)

        impressions = random.randint(*impression_range)
        reach = min(random.randint(*reach_range), impressions)

        # Engagement rates typically 2-10%
        engagement_rate = random.uniform(0.02, 0.10)
        total_engagement = int(impressions * engagement_rate)

        # Distribute engagement across types
        reactions = int(total_engagement * random.uniform(0.60, 0.75))
        comments = int(total_engagement * random.uniform(0.10, 0.20))
        reshares = total_engagement - reactions - comments

        return {
            'IMPRESSION': impressions,
            'MEMBERS_REACHED': reach,
            'REACTION': max(0, reactions),
            'COMMENT': max(0, comments),
            'RESHARE': max(0, reshares)
        }

    def get_member_posts(
        self,
        author_urn: str,
        start: int = 0,
        count: int = 50
    ) -> List[Dict]:
        """Retrieve mock posts"""
        # Return paginated results
        end = start + count
        return self.sample_posts[start:end]

    def get_post_analytics(
        self,
        post_urn: str,
        metric_type: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """Retrieve mock analytics for a specific post"""
        # Find the post
        post = next((p for p in self.sample_posts if p['urn'] == post_urn), None)

        if not post:
            return {'error': 'Post not found', 'count': 0}

        # Calculate post age
        post_date = datetime.fromisoformat(post['created_at'])
        age_days = (datetime.now() - post_date).days

        # Generate metrics for this post
        metrics = self._generate_engagement_metrics(age_days)

        return {
            'targetEntity': post_urn,
            'metricType': metric_type,
            'count': metrics.get(metric_type, 0),
            'dateRange': {
                'start': post_date.isoformat(),
                'end': datetime.now().isoformat()
            }
        }

    def get_aggregated_analytics(
        self,
        metric_type: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """Retrieve mock aggregated analytics"""
        # Filter posts by date range
        filtered_posts = self.sample_posts

        if start_date:
            filtered_posts = [
                p for p in filtered_posts
                if datetime.fromisoformat(p['created_at']) >= start_date
            ]

        if end_date:
            filtered_posts = [
                p for p in filtered_posts
                if datetime.fromisoformat(p['created_at']) <= end_date
            ]

        # Aggregate metrics across all posts
        total_count = 0
        for post in filtered_posts:
            post_date = datetime.fromisoformat(post['created_at'])
            age_days = (datetime.now() - post_date).days
            metrics = self._generate_engagement_metrics(age_days)
            total_count += metrics.get(metric_type, 0)

        return {
            'metricType': metric_type,
            'count': total_count,
            'postCount': len(filtered_posts),
            'dateRange': {
                'start': start_date.isoformat() if start_date else None,
                'end': end_date.isoformat() if end_date else None
            }
        }

    def get_member_info(self) -> Dict:
        """Return mock member profile information"""
        return {
            'id': 'MOCK_USER_123',
            'urn': self.member_urn,
            'firstName': 'Stephen',
            'lastName': 'Sklarew',
            'headline': 'Technology Leader | AI & Innovation',
            'profileUrl': 'https://www.linkedin.com/in/sklarew/'
        }

    def test_connection(self) -> bool:
        """Mock connection test always succeeds"""
        return True

    def get_all_post_analytics(self, post_urn: str) -> Dict:
        """
        Get all analytics metrics for a post at once
        Convenience method for mock testing
        """
        post = next((p for p in self.sample_posts if p['urn'] == post_urn), None)

        if not post:
            return {'error': 'Post not found'}

        post_date = datetime.fromisoformat(post['created_at'])
        age_days = (datetime.now() - post_date).days

        metrics = self._generate_engagement_metrics(age_days)

        return {
            'post_urn': post_urn,
            'post_content': post['content'],
            'post_type': post['post_type'],
            'created_at': post['created_at'],
            'age_days': age_days,
            'metrics': metrics
        }
