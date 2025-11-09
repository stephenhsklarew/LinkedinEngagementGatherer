#!/usr/bin/env python3
"""
Interactive OAuth authorization script.
Obtains and saves LinkedIn API access token.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.auth.oauth_handler import LinkedInOAuthHandler
from src.auth.token_manager import TokenManager


def main():
    """Run interactive OAuth flow"""
    print("="*60)
    print("  LinkedIn API Authorization")
    print("="*60)

    # Load environment variables
    load_dotenv()

    # Get credentials from environment
    client_id = os.getenv('LINKEDIN_CLIENT_ID')
    client_secret = os.getenv('LINKEDIN_CLIENT_SECRET')
    redirect_uri = os.getenv('LINKEDIN_REDIRECT_URI', 'http://localhost:8080/callback')

    if not client_id or not client_secret:
        print("\n✗ Error: Missing LinkedIn API credentials")
        print("  Please set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET in .env file")
        print("  Copy .env.example to .env and fill in your credentials.")
        return 1

    print(f"\nClient ID: {client_id[:20]}...")
    print(f"Redirect URI: {redirect_uri}")

    # Initialize OAuth handler
    scopes = [
        'r_basicprofile',
        'r_member_postAnalytics',
        'w_member_social'
    ]

    oauth_handler = LinkedInOAuthHandler(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scopes=scopes
    )

    print("\nRequired permissions:")
    for scope in scopes:
        print(f"  - {scope}")

    print("\n" + "-"*60)
    print("Starting OAuth flow...")
    print("-"*60)

    try:
        # Run interactive OAuth flow
        token_data = oauth_handler.authorize_interactive(port=8080)

        print("\n✓ Authorization successful!")
        print(f"  Access token obtained (expires in {token_data.get('expires_in', 0)} seconds)")

        # Save token
        token_manager = TokenManager()
        token_manager.save_token(token_data)

        print(f"  Token saved to: tokens.json")

        # Display token info
        token_info = token_manager.get_token_info()
        print(f"\nToken details:")
        print(f"  Expires at: {token_info['expires_at']}")
        print(f"  Time remaining: {token_info['time_remaining']}")

        print("\n" + "="*60)
        print("  Setup complete! You can now run collect_metrics.py")
        print("="*60 + "\n")

        return 0

    except KeyboardInterrupt:
        print("\n\n✗ Authorization cancelled by user")
        return 1

    except Exception as e:
        print(f"\n✗ Authorization failed: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
