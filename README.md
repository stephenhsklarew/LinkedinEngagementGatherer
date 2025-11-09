# LinkedIn Engagement Gatherer

A comprehensive Python tool for collecting, analyzing, and reporting LinkedIn post engagement metrics using the LinkedIn Member Post Analytics API.

## Features

✅ **Two Modes: Mock & Live**
- **Mock Mode**: Test with realistic sample data (no API access needed)
- **Live Mode**: Connect to real LinkedIn API once approved

✅ **Complete Data Collection**
- Fetch posts from your LinkedIn profile
- Collect engagement metrics (impressions, reactions, comments, shares, reach)
- Automatic pagination and date filtering
- Track collection runs for auditing

✅ **Rich Analytics**
- Top performing posts by any metric
- Engagement rate calculations
- Post type performance analysis
- Trend analysis over time
- Success criteria identification

✅ **Multiple Report Formats**
- Console output for quick checks
- CSV exports for Excel
- JSON for integrations
- Comprehensive summary reports

✅ **Production Ready**
- SQLite database with ORM (SQLAlchemy)
- OAuth 2.0 authentication
- Token management with auto-refresh
- Comprehensive logging
- Error handling and recovery
- Configurable via YAML

## Architecture

The system uses a **clean architecture** with dependency injection to allow easy switching between mock and real implementations:

```
┌─────────────────┐
│  Scripts        │  collect_metrics.py, generate_report.py
├─────────────────┤
│  Collectors     │  PostCollector, MetricsCollector
├─────────────────┤
│  Analytics      │  Analyzer, Reporter
├─────────────────┤
│  API Clients    │  MockClient ←→ RealClient (via Factory)
├─────────────────┤
│  Storage        │  DatabaseManager, SQLAlchemy Models
└─────────────────┘
```

## Quick Start

### 1. Installation

```bash
cd /Users/stephensklarew/Development/Scripts/LinkedinEngagementGatherer

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your LinkedIn API credentials (when available)
# For now, mock mode works without credentials
```

### 3. Test with Mock Data

```bash
# Collect mock engagement data
python3 scripts/collect_metrics.py

# Generate reports
python3 scripts/generate_report.py
```

That's it! You'll see realistic sample data collected and analyzed.

## Configuration

Edit `config.yaml` to customize behavior:

```yaml
api:
  mode: "mock"  # Change to "live" when API approved

mock:
  sample_posts: 20  # Number of mock posts
  date_range_days: 60

collection:
  lookback_days: 90  # How far back to fetch posts
  metrics:
    - IMPRESSION
    - MEMBERS_REACHED
    - REACTION
    - COMMENT
    - RESHARE

database:
  path: "data/engagement.db"

reporting:
  formats: [csv, json]
  output_dir: "reports"
```

## Usage

### Collecting Metrics

```bash
# Run collection (works in both mock and live mode)
python3 scripts/collect_metrics.py
```

Output:
```
============================================================
  LinkedIn Engagement Metrics Collector
============================================================

Mode: MOCK
✓ API connection successful
✓ Authenticated as: Stephen Sklarew

[1/2] Collecting posts from last 90 days...
✓ Collected 20 posts

[2/2] Collecting 5 metrics for posts...
✓ Collected 100 metrics

============================================================
  Collection Complete!
============================================================
  Posts collected:   20
  Metrics collected: 100
  Database:          data/engagement.db
============================================================
```

### Generating Reports

```bash
# Generate all reports
python3 scripts/generate_report.py

# Customize analysis
python3 scripts/generate_report.py --days 30 --top 10 --metric REACTION

# Console only
python3 scripts/generate_report.py --format console
```

### OAuth Authorization (for Live Mode)

Once you receive LinkedIn API approval:

```bash
# Run interactive authorization
python3 scripts/authorize.py
```

This will:
1. Open your browser for LinkedIn authorization
2. Start local callback server
3. Save access token to `tokens.json`

## Switching from Mock to Live

When your LinkedIn API access is approved:

1. **Update `.env`** with your credentials:
   ```bash
   LINKEDIN_CLIENT_ID=your_client_id
   LINKEDIN_CLIENT_SECRET=your_client_secret
   ```

2. **Run authorization**:
   ```bash
   python3 scripts/authorize.py
   ```

3. **Change mode in config.yaml**:
   ```yaml
   api:
     mode: "live"  # Changed from "mock"
   ```

4. **Run collection** - everything else stays the same!
   ```bash
   python3 scripts/collect_metrics.py
   ```

**That's it!** The system automatically uses the real LinkedIn API without any code changes.

## Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_mock_client.py -v
```

## Project Structure

```
LinkedinEngagementGatherer/
├── README.md               # This file
├── LICENSE                 # MIT License
├── requirements.txt        # Python dependencies
├── config.yaml            # Configuration
├── .env.example           # Environment template
├── .gitignore
│
├── src/                   # Source code
│   ├── api/              # API clients
│   │   ├── base_client.py       # Abstract interface
│   │   ├── mock_client.py       # Mock implementation
│   │   ├── linkedin_client.py   # Real implementation
│   │   └── client_factory.py    # Factory pattern
│   │
│   ├── auth/             # OAuth authentication
│   │   ├── oauth_handler.py
│   │   └── token_manager.py
│   │
│   ├── storage/          # Database layer
│   │   ├── models.py            # SQLAlchemy models
│   │   └── database.py          # Database operations
│   │
│   ├── collectors/       # Data collection
│   │   ├── post_collector.py
│   │   └── metrics_collector.py
│   │
│   └── analytics/        # Analytics & reporting
│       ├── analyzer.py
│       └── reporter.py
│
├── scripts/              # Executable scripts
│   ├── collect_metrics.py      # Main collection script
│   ├── generate_report.py      # Report generator
│   └── authorize.py             # OAuth authorization
│
├── tests/                # Test suite
│   ├── test_mock_client.py
│   ├── test_storage.py
│   └── test_collectors.py
│
├── data/                 # Data directory
│   └── engagement.db            # SQLite database
│
├── reports/              # Generated reports
└── logs/                 # Log files
```

## Database Schema

The system uses SQLite with SQLAlchemy ORM:

**Posts Table:**
- `post_id`, `post_urn`, `author_urn`
- `created_at`, `collected_at`, `updated_at`
- `content`, `post_type`, `visibility`

**Engagement Metrics Table:**
- `post_id` (foreign key)
- `metric_type` (IMPRESSION, REACTION, etc.)
- `count`, `date`, `collected_at`

**Collection Runs Table:**
- Tracks each collection run for auditing
- Status, timing, counts, errors

**Member Profile Table:**
- Stores profile information

## Available Metrics

The LinkedIn Member Post Analytics API provides these metrics:

- **IMPRESSION**: Total views of the post
- **MEMBERS_REACHED**: Unique members who saw the post
- **REACTION**: Total reactions (likes, celebrates, etc.)
- **COMMENT**: Number of comments
- **RESHARE**: Number of shares/reposts

## Analytics Features

### Top Performing Posts
```python
# Get top 10 posts by impressions
top_posts = analyzer.get_top_performing_posts(metric='IMPRESSION', limit=10)
```

### Summary Statistics
```python
# Last 30 days summary
summary = analyzer.get_summary_statistics(days=30)
# Returns: total posts, metrics, engagement rate, averages
```

### Post Type Analysis
```python
# Compare TEXT vs IMAGE vs VIDEO performance
type_stats = analyzer.analyze_post_types(days=30)
```

### Success Identification
```python
# Find posts meeting success criteria
successful = analyzer.identify_successful_posts(
    impression_threshold=1000,
    engagement_rate_threshold=0.05  # 5%
)
```

### Trend Analysis
```python
# Weekly trends over 90 days
trends = analyzer.get_engagement_trends(days=90, interval_days=7)
```

## Scheduling Automated Collection

### Using cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add daily collection at 6 AM
0 6 * * * cd /path/to/LinkedinEngagementGatherer && /path/to/venv/bin/python3 scripts/collect_metrics.py

# Add weekly report on Mondays at 9 AM
0 9 * * 1 cd /path/to/LinkedinEngagementGatherer && /path/to/venv/bin/python3 scripts/generate_report.py
```

### Using Python scheduler

```python
import schedule
import time

schedule.every().day.at("06:00").do(collect_metrics)
schedule.every().monday.at("09:00").do(generate_report)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## API Reference

### LinkedIn Member Post Analytics API

**Documentation**: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/post-statistics

**Required Permission**: `r_member_postAnalytics`

**Endpoints Used**:
- `GET /rest/posts?author={urn}&q=author` - Fetch member posts
- `GET /rest/memberCreatorPostAnalytics?q=entity` - Single post analytics
- `GET /rest/memberCreatorPostAnalytics?q=me` - Aggregated analytics

## Troubleshooting

### "No module named 'src'"
```bash
# Make sure you're running from project root
cd /Users/stephensklarew/Development/Scripts/LinkedinEngagementGatherer
python3 scripts/collect_metrics.py
```

### "Database not found"
```bash
# Run collection first
python3 scripts/collect_metrics.py
# Then generate reports
python3 scripts/generate_report.py
```

### "Access token expired"
```bash
# Re-authorize
python3 scripts/authorize.py
```

### Mock data looks the same every time
```bash
# Change random seed in config.yaml
mock:
  random_seed: 123  # Use different number
```

## Development

### Adding New Features

1. **New API endpoint**: Extend `LinkedInAPIClient` base class
2. **New metric**: Add to `config.yaml` metrics list
3. **New analysis**: Add method to `EngagementAnalyzer`
4. **New report format**: Extend `ReportGenerator`

### Running in Development

```bash
# Enable debug logging
# Edit config.yaml:
logging:
  level: "DEBUG"

# Enable SQL query logging
database:
  echo: true
```

## Contributing

This is a personal project, but feel free to fork and adapt for your needs!

## License

MIT License - See LICENSE file for details.

## Author

Stephen Sklarew

## Acknowledgments

- LinkedIn Member Post Analytics API (launched July 2025)
- Built with Python, SQLAlchemy, and requests

---

## Next Steps

1. ✅ **Test with mock data** - Already works!
2. ⏳ **Wait for LinkedIn API approval** - Pending
3. 🚀 **Switch to live mode** - Just change config
4. 📊 **Schedule automated collection** - Set up cron
5. 📈 **Analyze trends** - Generate insights

---

**Questions or Issues?**

Check logs in `logs/engagement.log` for detailed debugging information.
