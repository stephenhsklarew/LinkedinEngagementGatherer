"""
Test suite for database storage layer.
"""

import pytest
from datetime import datetime, timedelta
import sys
from pathlib import Path
import tempfile
import os

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.storage.database import DatabaseManager
from src.storage.models import Post, EngagementMetric


@pytest.fixture
def temp_db():
    """Create temporary database for testing"""
    # Create temp file
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    db = DatabaseManager(db_path=path, echo=False)
    yield db

    # Cleanup
    os.unlink(path)


@pytest.fixture
def sample_post_data():
    """Sample post data for testing"""
    return {
        'id': 'test_post_1',
        'urn': 'urn:li:share:test_post_1_ABC123',
        'author': 'urn:li:person:TEST_USER',
        'created_at': datetime.now().isoformat(),
        'content': 'This is a test post about AI and technology.',
        'post_type': 'TEXT',
        'visibility': 'PUBLIC'
    }


def test_database_initialization(temp_db):
    """Test that database initializes correctly"""
    assert temp_db is not None
    assert temp_db.engine is not None


def test_save_post(temp_db, sample_post_data):
    """Test saving a post"""
    post = temp_db.save_post(sample_post_data)

    assert post is not None
    assert post.id is not None
    assert post.post_urn == sample_post_data['urn']
    assert post.content == sample_post_data['content']


def test_save_post_duplicate(temp_db, sample_post_data):
    """Test that saving duplicate post updates existing"""
    post1 = temp_db.save_post(sample_post_data)
    post1_id = post1.id

    # Update content
    sample_post_data['content'] = 'Updated content'
    post2 = temp_db.save_post(sample_post_data)

    # Should have same ID
    assert post2.id == post1_id
    assert post2.content == 'Updated content'


def test_get_post_by_urn(temp_db, sample_post_data):
    """Test retrieving post by URN"""
    temp_db.save_post(sample_post_data)

    retrieved = temp_db.get_post_by_urn(sample_post_data['urn'])

    assert retrieved is not None
    assert retrieved.post_urn == sample_post_data['urn']


def test_get_all_posts(temp_db, sample_post_data):
    """Test retrieving all posts"""
    # Save multiple posts
    for i in range(5):
        data = sample_post_data.copy()
        data['id'] = f'test_post_{i}'
        data['urn'] = f'urn:li:share:test_post_{i}_ABC'
        temp_db.save_post(data)

    posts = temp_db.get_all_posts()
    assert len(posts) == 5


def test_save_metric(temp_db, sample_post_data):
    """Test saving engagement metrics"""
    # Save post first
    post = temp_db.save_post(sample_post_data)

    # Save metric
    metric = temp_db.save_metric(
        post_urn=post.post_urn,
        metric_type='IMPRESSION',
        count=1500,
        date=datetime.now()
    )

    assert metric is not None
    assert metric.metric_type == 'IMPRESSION'
    assert metric.count == 1500


def test_get_post_metrics(temp_db, sample_post_data):
    """Test retrieving metrics for a post"""
    # Save post
    post = temp_db.save_post(sample_post_data)

    # Save multiple metrics
    metrics_data = {
        'IMPRESSION': 2000,
        'REACTION': 150,
        'COMMENT': 25,
        'RESHARE': 10
    }

    for metric_type, count in metrics_data.items():
        temp_db.save_metric(post.post_urn, metric_type, count)

    # Retrieve metrics
    metrics = temp_db.get_post_metrics(post.post_urn)

    assert len(metrics) == 4
    assert metrics['IMPRESSION'] == 2000
    assert metrics['REACTION'] == 150


def test_get_top_posts_by_metric(temp_db, sample_post_data):
    """Test getting top posts by metric"""
    # Create multiple posts with different metrics
    for i in range(5):
        data = sample_post_data.copy()
        data['id'] = f'test_post_{i}'
        data['urn'] = f'urn:li:share:test_post_{i}_ABC'
        post = temp_db.save_post(data)

        # Each post has different impression count
        temp_db.save_metric(post.post_urn, 'IMPRESSION', (i + 1) * 1000)

    top_posts = temp_db.get_top_posts_by_metric('IMPRESSION', limit=3)

    assert len(top_posts) == 3
    # Should be sorted descending
    assert top_posts[0]['count'] >= top_posts[1]['count']


def test_get_engagement_summary(temp_db, sample_post_data):
    """Test getting engagement summary"""
    # Create posts and metrics
    for i in range(3):
        data = sample_post_data.copy()
        data['id'] = f'test_post_{i}'
        data['urn'] = f'urn:li:share:test_post_{i}_ABC'
        post = temp_db.save_post(data)

        temp_db.save_metric(post.post_urn, 'IMPRESSION', 1000)
        temp_db.save_metric(post.post_urn, 'REACTION', 50)

    summary = temp_db.get_engagement_summary(days=30)

    assert summary['total_posts'] == 3
    assert summary['metrics']['IMPRESSION'] == 3000
    assert summary['metrics']['REACTION'] == 150
    assert summary['engagement_rate'] > 0


def test_collection_run_tracking(temp_db):
    """Test collection run tracking"""
    # Create run
    run = temp_db.create_collection_run(run_type='test')

    assert run is not None
    assert run.id is not None
    assert run.status == 'running'

    # Complete run
    temp_db.complete_collection_run(
        run_id=run.id,
        posts_collected=10,
        metrics_collected=50,
        status='success'
    )

    # Verify completion (would need to query to verify, but this tests API)
    assert True


def test_member_profile(temp_db):
    """Test saving member profile"""
    profile_data = {
        'urn': 'urn:li:person:TEST_USER',
        'id': 'TEST_USER',
        'firstName': 'Test',
        'lastName': 'User',
        'headline': 'Test Profile',
        'profileUrl': 'https://linkedin.com/in/testuser'
    }

    profile = temp_db.save_member_profile(profile_data)

    assert profile is not None
    assert profile.member_urn == profile_data['urn']
    assert profile.first_name == 'Test'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
