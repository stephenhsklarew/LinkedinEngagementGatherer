#!/usr/bin/env python3
"""
Main script to collect LinkedIn engagement metrics.
Can be run manually or scheduled via cron.
"""

import os
import sys
import yaml
import logging
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api.client_factory import create_linkedin_client
from src.storage.database import DatabaseManager
from src.collectors.post_collector import PostCollector
from src.collectors.metrics_collector import MetricsCollector
from src.auth.token_manager import TokenManager


def setup_logging(config):
    """Configure logging"""
    log_config = config.get('logging', {})
    log_level = log_config.get('level', 'INFO')
    log_format = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    log_file = log_config.get('file', 'logs/engagement.log')

    # Ensure log directory exists
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, log_level),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )


def load_config(config_path='config.yaml'):
    """Load configuration file"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def get_access_token(config):
    """Get access token (from env or token manager)"""
    # Try environment variable first
    token = os.getenv('LINKEDIN_ACCESS_TOKEN')

    if not token:
        # Try token manager
        token_manager = TokenManager()
        token = token_manager.get_valid_token()

    # In mock mode, token is not required
    if not token and config.get('api', {}).get('mode') != 'mock':
        logging.warning("No access token found. Please set LINKEDIN_ACCESS_TOKEN or run authorization.")

    return token


def main():
    """Main collection workflow"""
    print("="*60)
    print("  LinkedIn Engagement Metrics Collector")
    print("="*60)

    # Load environment variables
    load_dotenv()

    # Load configuration
    config = load_config()
    setup_logging(config)

    logger = logging.getLogger(__name__)
    logger.info("Starting engagement metrics collection")

    try:
        # Get API mode
        api_mode = config.get('api', {}).get('mode', 'mock')
        print(f"\nMode: {api_mode.upper()}")

        # Get access token
        access_token = get_access_token(config)

        # Create API client
        api_client = create_linkedin_client(config, access_token)
        logger.info(f"Created API client in {api_mode} mode")

        # Test connection
        if api_client.test_connection():
            print("✓ API connection successful")
            logger.info("API connection test passed")
        else:
            print("✗ API connection failed")
            logger.error("API connection test failed")
            return 1

        # Get member info
        member_info = api_client.get_member_info()
        member_urn = member_info['urn']
        print(f"✓ Authenticated as: {member_info.get('firstName', '')} {member_info.get('lastName', '')}")
        logger.info(f"Member URN: {member_urn}")

        # Initialize database
        db_path = config.get('database', {}).get('path', 'data/engagement.db')
        db_manager = DatabaseManager(db_path)
        logger.info(f"Database initialized: {db_path}")

        # Save member profile
        db_manager.save_member_profile(member_info)

        # Create collection run
        run = db_manager.create_collection_run(run_type='manual')
        logger.info(f"Created collection run: {run.id}")

        # Initialize collectors
        post_collector = PostCollector(api_client, db_manager)
        metrics_collector = MetricsCollector(api_client, db_manager)

        # Collection parameters
        lookback_days = config.get('collection', {}).get('lookback_days', 90)
        metric_types = config.get('collection', {}).get('metrics', [
            'IMPRESSION', 'MEMBERS_REACHED', 'REACTION', 'COMMENT', 'RESHARE'
        ])

        # Step 1: Collect posts
        print(f"\n[1/2] Collecting posts from last {lookback_days} days...")
        logger.info(f"Collecting posts (lookback: {lookback_days} days)")

        post_ids = post_collector.collect_recent_posts(member_urn, days_back=lookback_days)

        print(f"✓ Collected {len(post_ids)} posts")
        logger.info(f"Collected {len(post_ids)} posts")

        # Step 2: Collect metrics
        print(f"\n[2/2] Collecting {len(metric_types)} metrics for posts...")
        logger.info(f"Collecting metrics: {metric_types}")

        metrics_count = metrics_collector.collect_metrics_for_all_posts(metric_types)

        print(f"✓ Collected {metrics_count} metrics")
        logger.info(f"Collected {metrics_count} metrics")

        # Complete collection run
        db_manager.complete_collection_run(
            run_id=run.id,
            posts_collected=len(post_ids),
            metrics_collected=metrics_count,
            status='success'
        )

        # Summary
        print("\n" + "="*60)
        print("  Collection Complete!")
        print("="*60)
        print(f"  Posts collected:   {len(post_ids)}")
        print(f"  Metrics collected: {metrics_count}")
        print(f"  Database:          {db_path}")
        print("="*60 + "\n")

        logger.info("Collection completed successfully")
        return 0

    except Exception as e:
        logger.error(f"Collection failed: {e}", exc_info=True)
        print(f"\n✗ Error: {e}")

        # Mark run as failed if it exists
        try:
            if 'run' in locals():
                db_manager.complete_collection_run(
                    run_id=run.id,
                    posts_collected=len(post_ids) if 'post_ids' in locals() else 0,
                    metrics_collected=0,
                    status='failed',
                    error_message=str(e)
                )
        except:
            pass

        return 1


if __name__ == '__main__':
    sys.exit(main())
