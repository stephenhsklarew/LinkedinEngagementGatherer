#!/usr/bin/env python3
"""
Generate analytics reports from collected engagement data.
"""

import sys
import yaml
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.storage.database import DatabaseManager
from src.analytics.analyzer import EngagementAnalyzer
from src.analytics.reporter import ReportGenerator


def load_config(config_path='config.yaml'):
    """Load configuration file"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main reporting workflow"""
    parser = argparse.ArgumentParser(description='Generate LinkedIn engagement reports')
    parser.add_argument('--days', type=int, default=30, help='Number of days to analyze')
    parser.add_argument('--top', type=int, default=10, help='Number of top posts to show')
    parser.add_argument('--format', choices=['console', 'csv', 'json', 'all'], default='all',
                        help='Report format')
    parser.add_argument('--metric', default='IMPRESSION', help='Metric to rank top posts by')

    args = parser.parse_args()

    print("="*60)
    print("  LinkedIn Engagement Analytics Report")
    print("="*60)

    # Load configuration
    config = load_config()

    # Initialize database
    db_path = config.get('database', {}).get('path', 'data/engagement.db')
    if not Path(db_path).exists():
        print(f"\n✗ Error: Database not found at {db_path}")
        print("  Run collect_metrics.py first to gather data.")
        return 1

    db_manager = DatabaseManager(db_path)

    # Initialize analyzer and reporter
    analyzer = EngagementAnalyzer(db_manager)
    output_dir = config.get('reporting', {}).get('output_dir', 'reports')
    reporter = ReportGenerator(output_dir)

    try:
        # Generate summary statistics
        print(f"\nAnalyzing last {args.days} days...")
        summary = analyzer.get_summary_statistics(days=args.days)

        # Get top posts
        top_posts = analyzer.get_top_performing_posts(metric=args.metric, limit=args.top)

        # Analyze post types
        type_stats = analyzer.analyze_post_types(days=args.days)

        # Generate reports based on format
        if args.format in ['console', 'all']:
            reporter.print_summary_to_console(summary)

            if top_posts:
                print(f"Top {len(top_posts)} Posts by {args.metric}:")
                print("-" * 60)
                for i, post_data in enumerate(top_posts[:5], 1):
                    metrics = post_data.get('metrics', {})
                    print(f"\n{i}. {post_data['post_type']} - {post_data['created_at'].strftime('%Y-%m-%d')}")
                    print(f"   {post_data['content'][:80]}...")
                    print(f"   Impressions: {metrics.get('IMPRESSION', 0):,} | "
                          f"Reactions: {metrics.get('REACTION', 0):,} | "
                          f"Engagement: {post_data['engagement_rate']:.2%}")

        if args.format in ['csv', 'json', 'all']:
            print("\nGenerating report files...")
            reports = reporter.generate_full_report(summary, top_posts, type_stats)

            print("\n✓ Reports generated:")
            for report_type, file_path in reports.items():
                print(f"  {report_type:15s} → {file_path}")

        print("\n" + "="*60 + "\n")
        return 0

    except Exception as e:
        print(f"\n✗ Error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
