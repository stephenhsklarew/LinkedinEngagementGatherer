"""
Report generator - create formatted reports from analytics data.
"""

import json
import csv
from pathlib import Path
from typing import Dict, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate reports from engagement analytics"""

    def __init__(self, output_dir: str = "reports"):
        """
        Initialize report generator

        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_summary_report(self, summary_data: Dict, filename: str = None) -> str:
        """
        Generate a summary report

        Args:
            summary_data: Summary statistics dictionary
            filename: Output filename (auto-generated if None)

        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"summary_report_{timestamp}.json"

        output_path = self.output_dir / filename

        with open(output_path, 'w') as f:
            json.dump(summary_data, f, indent=2, default=str)

        logger.info(f"Generated summary report: {output_path}")
        return str(output_path)

    def generate_top_posts_csv(self, top_posts: List[Dict], filename: str = None) -> str:
        """
        Generate CSV of top performing posts

        Args:
            top_posts: List of top post dictionaries
            filename: Output filename (auto-generated if None)

        Returns:
            Path to generated CSV
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"top_posts_{timestamp}.csv"

        output_path = self.output_dir / filename

        # Define CSV fields
        fieldnames = [
            'post_id',
            'created_at',
            'post_type',
            'content_preview',
            'impressions',
            'reach',
            'reactions',
            'comments',
            'reshares',
            'engagement_rate'
        ]

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for post_data in top_posts:
                metrics = post_data.get('metrics', {})

                row = {
                    'post_id': post_data.get('post_urn', ''),
                    'created_at': post_data.get('created_at', ''),
                    'post_type': post_data.get('post_type', ''),
                    'content_preview': post_data.get('content', '')[:100],
                    'impressions': metrics.get('IMPRESSION', 0),
                    'reach': metrics.get('MEMBERS_REACHED', 0),
                    'reactions': metrics.get('REACTION', 0),
                    'comments': metrics.get('COMMENT', 0),
                    'reshares': metrics.get('RESHARE', 0),
                    'engagement_rate': f"{post_data.get('engagement_rate', 0):.4f}"
                }

                writer.writerow(row)

        logger.info(f"Generated top posts CSV: {output_path}")
        return str(output_path)

    def generate_post_type_analysis_csv(self, type_stats: Dict, filename: str = None) -> str:
        """
        Generate CSV of post type performance analysis

        Args:
            type_stats: Post type statistics dictionary
            filename: Output filename

        Returns:
            Path to generated CSV
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"post_type_analysis_{timestamp}.csv"

        output_path = self.output_dir / filename

        fieldnames = [
            'post_type',
            'count',
            'avg_impressions',
            'avg_reactions',
            'avg_comments',
            'avg_reshares',
            'engagement_rate'
        ]

        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for post_type, stats in type_stats.items():
                row = {
                    'post_type': post_type,
                    'count': stats.get('count', 0),
                    'avg_impressions': f"{stats.get('avg_impressions', 0):.2f}",
                    'avg_reactions': f"{stats.get('avg_reactions', 0):.2f}",
                    'avg_comments': f"{stats.get('avg_comments', 0):.2f}",
                    'avg_reshares': f"{stats.get('avg_reshares', 0):.2f}",
                    'engagement_rate': f"{stats.get('engagement_rate', 0):.4f}"
                }

                writer.writerow(row)

        logger.info(f"Generated post type analysis CSV: {output_path}")
        return str(output_path)

    def generate_full_report(
        self,
        summary_data: Dict,
        top_posts: List[Dict],
        type_stats: Dict
    ) -> Dict[str, str]:
        """
        Generate all report formats

        Args:
            summary_data: Summary statistics
            top_posts: Top performing posts
            type_stats: Post type statistics

        Returns:
            Dictionary mapping report types to file paths
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        reports = {}

        # Summary JSON
        reports['summary'] = self.generate_summary_report(
            summary_data,
            f"summary_{timestamp}.json"
        )

        # Top posts CSV
        reports['top_posts'] = self.generate_top_posts_csv(
            top_posts,
            f"top_posts_{timestamp}.csv"
        )

        # Post type analysis CSV
        reports['post_types'] = self.generate_post_type_analysis_csv(
            type_stats,
            f"post_types_{timestamp}.csv"
        )

        # Combined JSON report
        full_report = {
            'generated_at': timestamp,
            'summary': summary_data,
            'top_posts': top_posts,
            'post_type_analysis': type_stats
        }

        combined_path = self.output_dir / f"full_report_{timestamp}.json"
        with open(combined_path, 'w') as f:
            json.dump(full_report, f, indent=2, default=str)

        reports['full'] = str(combined_path)

        logger.info(f"Generated full report suite: {len(reports)} files")
        return reports

    def print_summary_to_console(self, summary_data: Dict):
        """
        Print formatted summary to console

        Args:
            summary_data: Summary statistics
        """
        print("\n" + "="*60)
        print("  LINKEDIN ENGAGEMENT SUMMARY")
        print("="*60)

        print(f"\nTime Period: Last {summary_data.get('date_range_days', 0)} days")
        print(f"Total Posts: {summary_data.get('total_posts', 0)}")

        metrics = summary_data.get('metrics', {})
        print(f"\nTotal Metrics:")
        print(f"  Impressions:      {metrics.get('IMPRESSION', 0):,}")
        print(f"  Members Reached:  {metrics.get('MEMBERS_REACHED', 0):,}")
        print(f"  Reactions:        {metrics.get('REACTION', 0):,}")
        print(f"  Comments:         {metrics.get('COMMENT', 0):,}")
        print(f"  Reshares:         {metrics.get('RESHARE', 0):,}")

        engagement_rate = summary_data.get('engagement_rate', 0)
        print(f"\nOverall Engagement Rate: {engagement_rate:.2%}")

        if 'avg_per_post' in summary_data:
            avg = summary_data['avg_per_post']
            print(f"\nAverage Per Post:")
            print(f"  Impressions:  {avg.get('IMPRESSION', 0):.1f}")
            print(f"  Reactions:    {avg.get('REACTION', 0):.1f}")
            print(f"  Comments:     {avg.get('COMMENT', 0):.1f}")
            print(f"  Reshares:     {avg.get('RESHARE', 0):.1f}")

        print("\n" + "="*60 + "\n")
