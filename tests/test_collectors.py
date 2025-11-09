"""
Test suite for data collectors.
"""

import pytest
from datetime import datetime
import sys
from pathlib import Path
import tempfile
import os

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api.mock_client import MockLinkedInClient
from src.storage.database import DatabaseManager
from src.collectors.post_collector import PostCollector
from src.collectors.metrics_collector import MetricsCollector


@pytest.fixture
def temp_db():
    """Create temporary database"""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    db = DatabaseManager(db_path=path, echo=False)
    yield db
    os.unlink(path)


@pytest.fixture
def mock_client():
    """Create mock API client"""
    config = {
        'mock': {
            'sample_posts': 10,
            'date_range_days': 30,
            'random_seed': 42
        }
    }
    return MockLinkedInClient(config)


@pytest.fixture
def post_collector(mock_client, temp_db):
    """Create post collector"""
    return PostCollector(mock_client, temp_db)


@pytest.fixture
def metrics_collector(mock_client, temp_db):
    """Create metrics collector"""
    return MetricsCollector(mock_client, temp_db)


def test_collect_recent_posts(post_collector, mock_client):
    """Test collecting recent posts"""
    member_urn = mock_client.member_urn

    post_ids = post_collector.collect_recent_posts(member_urn, days_back=30)

    assert len(post_ids) > 0
    assert all(isinstance(post_id, int) for post_id in post_ids)


def test_collect_all_posts(post_collector, mock_client):
    """Test collecting all posts"""
    member_urn = mock_client.member_urn

    post_ids = post_collector.collect_all_posts(member_urn)

    # Should get all 10 mock posts
    assert len(post_ids) == 10


def test_collect_post_metrics(metrics_collector, post_collector, mock_client, temp_db):
    """Test collecting metrics for a single post"""
    # First collect posts
    member_urn = mock_client.member_urn
    post_ids = post_collector.collect_recent_posts(member_urn, days_back=30)

    # Get first post
    posts = temp_db.get_all_posts(limit=1)
    post = posts[0]

    # Collect metrics
    metric_types = ['IMPRESSION', 'REACTION', 'COMMENT']
    count = metrics_collector.collect_post_metrics(post.post_urn, metric_types)

    assert count == 3


def test_collect_metrics_for_multiple_posts(metrics_collector, post_collector, mock_client, temp_db):
    """Test collecting metrics for multiple posts"""
    # Collect posts first
    member_urn = mock_client.member_urn
    post_collector.collect_recent_posts(member_urn, days_back=30)

    # Get all post URNs
    posts = temp_db.get_all_posts()
    post_urns = [post.post_urn for post in posts[:3]]  # Just test 3 posts

    # Collect metrics
    metric_types = ['IMPRESSION', 'REACTION']
    count = metrics_collector.collect_metrics_for_posts(post_urns, metric_types)

    # Should have collected 2 metrics x 3 posts = 6 metrics
    assert count == 6


def test_collect_metrics_for_all_posts(metrics_collector, post_collector, mock_client, temp_db):
    """Test collecting metrics for all posts in database"""
    # Collect posts first
    member_urn = mock_client.member_urn
    post_collector.collect_recent_posts(member_urn, days_back=30)

    # Collect metrics for all
    metric_types = ['IMPRESSION']
    count = metrics_collector.collect_metrics_for_all_posts(metric_types)

    assert count > 0


def test_collect_aggregated_metrics(metrics_collector):
    """Test collecting aggregated metrics"""
    metric_types = ['IMPRESSION', 'REACTION']

    aggregated = metrics_collector.collect_aggregated_metrics(metric_types)

    assert 'IMPRESSION' in aggregated
    assert 'REACTION' in aggregated
    assert aggregated['IMPRESSION'] > 0


def test_end_to_end_collection(post_collector, metrics_collector, mock_client, temp_db):
    """Test complete end-to-end collection workflow"""
    # Step 1: Collect posts
    member_urn = mock_client.member_urn
    post_ids = post_collector.collect_recent_posts(member_urn, days_back=30)

    assert len(post_ids) > 0

    # Step 2: Collect metrics for all posts
    metric_types = ['IMPRESSION', 'MEMBERS_REACHED', 'REACTION', 'COMMENT', 'RESHARE']
    metrics_count = metrics_collector.collect_metrics_for_all_posts(metric_types, limit=5)

    # Should have 5 metrics x number of posts
    assert metrics_count == 5 * 5  # 5 posts x 5 metrics

    # Step 3: Verify data in database
    posts = temp_db.get_all_posts()
    assert len(posts) > 0

    # Check metrics for first post
    post = posts[0]
    metrics = temp_db.get_post_metrics(post.post_urn)

    assert 'IMPRESSION' in metrics
    assert metrics['IMPRESSION'] > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
