"""
Real LinkedIn API client implementation.
Ready to use once Community Management API approval is granted.
"""

import requests
from typing import List, Dict, Optional
from datetime import datetime
from .base_client import LinkedInAPIClient


class RealLinkedInClient(LinkedInAPIClient):
    """Real LinkedIn API implementation using Member Post Analytics API"""

    def __init__(self, config: Dict, access_token: str):
        """
        Initialize real LinkedIn API client

        Args:
            config: Configuration dictionary
            access_token: OAuth 2.0 access token
        """
        self.config = config
        self.api_config = config.get('api', {})
        self.access_token = access_token

        self.base_url = self.api_config.get('base_url', 'https://api.linkedin.com/rest')
        self.timeout = self.api_config.get('timeout', 30)

        # Session for connection pooling
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'LinkedIn-Version': '202508',  # API version
            'X-RestLi-Protocol-Version': '2.0.0'
        })

        # Member URN (will be fetched on first use)
        self._member_urn = None

    @property
    def member_urn(self) -> str:
        """Lazy load member URN"""
        if not self._member_urn:
            info = self.get_member_info()
            self._member_urn = info.get('urn')
        return self._member_urn

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict:
        """
        Make an API request with error handling

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (relative to base_url)
            params: Query parameters
            data: Request body data

        Returns:
            Response JSON as dictionary

        Raises:
            requests.RequestException: On API error
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=data,
                timeout=self.timeout
            )

            response.raise_for_status()
            return response.json() if response.text else {}

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                raise Exception("Unauthorized - access token may be expired")
            elif e.response.status_code == 403:
                raise Exception("Forbidden - check API permissions (r_member_postAnalytics required)")
            elif e.response.status_code == 404:
                raise Exception("Resource not found")
            else:
                raise Exception(f"HTTP {e.response.status_code}: {e.response.text}")

        except requests.exceptions.Timeout:
            raise Exception(f"Request timeout after {self.timeout} seconds")

        except requests.exceptions.RequestException as e:
            raise Exception(f"API request failed: {str(e)}")

    def get_member_posts(
        self,
        author_urn: str,
        start: int = 0,
        count: int = 50
    ) -> List[Dict]:
        """
        Retrieve posts by member using Posts API

        API Endpoint: GET /posts?author={urn}&q=author
        Documentation: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
        """
        params = {
            'author': author_urn,
            'q': 'author',
            'start': start,
            'count': min(count, 100)  # LinkedIn max is 100
        }

        response = self._make_request('GET', '/posts', params=params)

        # Extract posts from response
        posts = response.get('elements', [])

        # Transform to consistent format
        return [self._transform_post(post) for post in posts]

    def _transform_post(self, post: Dict) -> Dict:
        """Transform LinkedIn API post format to internal format"""
        return {
            'id': post.get('id'),
            'urn': post.get('id'),  # In REST API, id is the URN
            'author': post.get('author'),
            'created_at': post.get('createdAt'),
            'content': post.get('commentary', ''),
            'post_type': self._detect_post_type(post),
            'visibility': post.get('visibility', {}).get('com.linkedin.ugc.MemberNetworkVisibility', 'PUBLIC')
        }

    def _detect_post_type(self, post: Dict) -> str:
        """Detect post type from post content"""
        content = post.get('content', {})

        if 'media' in content:
            media = content['media']
            if 'id' in media:
                # Has media attachment
                media_type = media.get('mediaType', 'IMAGE')
                return media_type.upper()

        if 'article' in content:
            return 'ARTICLE'

        if 'poll' in content:
            return 'POLL'

        return 'TEXT'

    def get_post_analytics(
        self,
        post_urn: str,
        metric_type: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """
        Retrieve analytics for a specific post

        API Endpoint: GET /memberCreatorPostAnalytics?q=entity
        Documentation: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/post-statistics
        """
        params = {
            'q': 'entity',
            'entity': post_urn,
            'queryType': metric_type
        }

        # Add date range if provided
        if start_date or end_date:
            date_range = {}
            if start_date:
                date_range['start'] = int(start_date.timestamp() * 1000)  # Convert to milliseconds
            if end_date:
                date_range['end'] = int(end_date.timestamp() * 1000)

            params['dateRange'] = date_range

        response = self._make_request('GET', '/memberCreatorPostAnalytics', params=params)

        # Extract first element from response
        elements = response.get('elements', [])
        if not elements:
            return {'error': 'No data found', 'count': 0}

        return elements[0]

    def get_aggregated_analytics(
        self,
        metric_type: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """
        Retrieve aggregated analytics across all member posts

        API Endpoint: GET /memberCreatorPostAnalytics?q=me
        Documentation: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/post-statistics
        """
        params = {
            'q': 'me',
            'queryType': metric_type
        }

        # Add date range if provided
        if start_date or end_date:
            date_range = {}
            if start_date:
                date_range['start'] = int(start_date.timestamp() * 1000)
            if end_date:
                date_range['end'] = int(end_date.timestamp() * 1000)

            params['dateRange'] = date_range

        response = self._make_request('GET', '/memberCreatorPostAnalytics', params=params)

        # Extract aggregated data
        elements = response.get('elements', [])
        if not elements:
            return {'error': 'No data found', 'count': 0}

        return elements[0]

    def get_member_info(self) -> Dict:
        """
        Get authenticated member's profile information

        API Endpoint: GET /me
        Documentation: https://learn.microsoft.com/en-us/linkedin/shared/integrations/people/profile-api
        """
        response = self._make_request('GET', '/me')

        return {
            'id': response.get('id'),
            'urn': f"urn:li:person:{response.get('id')}",
            'firstName': response.get('localizedFirstName', ''),
            'lastName': response.get('localizedLastName', ''),
            'headline': response.get('localizedHeadline', ''),
            'profileUrl': response.get('publicProfileUrl', '')
        }

    def test_connection(self) -> bool:
        """Test if API connection is working"""
        try:
            self.get_member_info()
            return True
        except Exception:
            return False

    def get_video_analytics(
        self,
        post_urn: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """
        Retrieve video-specific analytics

        API Endpoint: GET /memberCreatorVideoAnalytics?q=entity
        Available from version 202506+
        """
        params = {
            'q': 'entity',
            'entity': post_urn
        }

        if start_date or end_date:
            date_range = {}
            if start_date:
                date_range['start'] = int(start_date.timestamp() * 1000)
            if end_date:
                date_range['end'] = int(end_date.timestamp() * 1000)

            params['dateRange'] = date_range

        try:
            response = self._make_request('GET', '/memberCreatorVideoAnalytics', params=params)
            elements = response.get('elements', [])
            return elements[0] if elements else {}
        except Exception:
            # Video analytics may not be available for all posts
            return {'error': 'Video analytics not available'}
