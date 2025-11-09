"""
Test suite for mock LinkedIn API client.
"""

import pytest
from datetime import datetime
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api.mock_client import MockLinkedInClient


@pytest.fixture
def mock_config():
    """Sample configuration for testing"""
    return {
        'mock': {
            'sample_posts': 10,
            'date_range_days': 30,
            'randomize': True,
            'random_seed': 42
        }
    }


@pytest.fixture
def mock_client(mock_config):
    """Create mock client for testing"""
    return MockLinkedInClient(mock_config)


def test_mock_client_initialization(mock_client):
    """Test that mock client initializes correctly"""
    assert mock_client is not None
    assert mock_client.member_urn == "urn:li:person:MOCK_USER_123"
    assert len(mock_client.sample_posts) == 10


def test_get_member_info(mock_client):
    """Test getting member information"""
    info = mock_client.get_member_info()

    assert info is not None
    assert 'urn' in info
    assert info['firstName'] == 'Stephen'
    assert info['lastName'] == 'Sklarew'


def test_get_member_posts(mock_client):
    """Test retrieving member posts"""
    posts = mock_client.get_member_posts(
        author_urn="urn:li:person:MOCK_USER_123",
        start=0,
        count=5
    )

    assert len(posts) == 5
    assert all('id' in post for post in posts)
    assert all('urn' in post for post in posts)
    assert all('content' in post for post in posts)
    assert all('created_at' in post for post in posts)


def test_get_member_posts_pagination(mock_client):
    """Test pagination of posts"""
    page1 = mock_client.get_member_posts(author_urn="urn:li:person:MOCK_USER_123", start=0, count=5)
    page2 = mock_client.get_member_posts(author_urn="urn:li:person:MOCK_USER_123", start=5, count=5)

    # Should get different posts
    assert page1[0]['id'] != page2[0]['id']


def test_get_post_analytics(mock_client):
    """Test getting analytics for a specific post"""
    posts = mock_client.get_member_posts(author_urn="urn:li:person:MOCK_USER_123", start=0, count=1)
    post_urn = posts[0]['urn']

    analytics = mock_client.get_post_analytics(
        post_urn=post_urn,
        metric_type='IMPRESSION'
    )

    assert analytics is not None
    assert 'count' in analytics
    assert analytics['count'] > 0
    assert analytics['metricType'] == 'IMPRESSION'
    assert analytics['targetEntity'] == post_urn


def test_get_all_metric_types(mock_client):
    """Test getting all metric types for a post"""
    posts = mock_client.get_member_posts(author_urn="urn:li:person:MOCK_USER_123", start=0, count=1)
    post_urn = posts[0]['urn']

    metric_types = ['IMPRESSION', 'MEMBERS_REACHED', 'REACTION', 'COMMENT', 'RESHARE']

    for metric_type in metric_types:
        analytics = mock_client.get_post_analytics(post_urn=post_urn, metric_type=metric_type)
        assert analytics is not None
        assert 'count' in analytics
        assert analytics['count'] >= 0


def test_get_aggregated_analytics(mock_client):
    """Test getting aggregated analytics"""
    analytics = mock_client.get_aggregated_analytics(metric_type='IMPRESSION')

    assert analytics is not None
    assert 'count' in analytics
    assert analytics['count'] > 0
    assert analytics['metricType'] == 'IMPRESSION'
    assert 'postCount' in analytics


def test_connection_test(mock_client):
    """Test connection testing"""
    assert mock_client.test_connection() is True


def test_get_all_post_analytics(mock_client):
    """Test convenience method for getting all analytics"""
    posts = mock_client.get_member_posts(author_urn="urn:li:person:MOCK_USER_123", start=0, count=1)
    post_urn = posts[0]['urn']

    all_analytics = mock_client.get_all_post_analytics(post_urn)

    assert all_analytics is not None
    assert 'metrics' in all_analytics
    assert 'IMPRESSION' in all_analytics['metrics']
    assert 'REACTION' in all_analytics['metrics']
    assert 'post_content' in all_analytics


def test_post_age_affects_metrics(mock_client):
    """Test that older posts have more engagement"""
    posts = mock_client.get_member_posts(author_urn="urn:li:person:MOCK_USER_123", start=0, count=10)

    # Sort by date
    posts_by_date = sorted(posts, key=lambda x: x['created_at'])

    oldest_post = posts_by_date[0]
    newest_post = posts_by_date[-1]

    oldest_analytics = mock_client.get_post_analytics(oldest_post['urn'], 'IMPRESSION')
    newest_analytics = mock_client.get_post_analytics(newest_post['urn'], 'IMPRESSION')

    # Older posts should generally have more impressions
    assert oldest_analytics['count'] >= newest_analytics['count']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
