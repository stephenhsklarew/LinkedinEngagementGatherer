"""
Token manager for storing and refreshing access tokens.
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict
from datetime import datetime, timedelta


class TokenManager:
    """Manage LinkedIn OAuth tokens with automatic refresh"""

    def __init__(self, token_file: str = "tokens.json"):
        """
        Initialize token manager

        Args:
            token_file: Path to file for storing tokens
        """
        self.token_file = Path(token_file)

    def save_token(self, token_data: Dict):
        """
        Save token data to file

        Args:
            token_data: Dictionary containing access_token, expires_in, etc.
        """
        # Calculate expiration timestamp
        expires_in = token_data.get('expires_in', 3600)
        expires_at = datetime.now() + timedelta(seconds=expires_in)

        # Add expiration timestamp to data
        token_data['expires_at'] = expires_at.isoformat()

        # Save to file
        with open(self.token_file, 'w') as f:
            json.dump(token_data, f, indent=2)

        # Secure permissions (only owner can read/write)
        os.chmod(self.token_file, 0o600)

    def load_token(self) -> Optional[Dict]:
        """
        Load token data from file

        Returns:
            Token dictionary or None if file doesn't exist
        """
        if not self.token_file.exists():
            return None

        with open(self.token_file, 'r') as f:
            return json.load(f)

    def get_valid_token(self) -> Optional[str]:
        """
        Get a valid access token (non-expired)

        Returns:
            Access token string or None if no valid token
        """
        token_data = self.load_token()

        if not token_data:
            return None

        # Check if token is expired
        expires_at = datetime.fromisoformat(token_data.get('expires_at', ''))
        if datetime.now() >= expires_at:
            return None

        return token_data.get('access_token')

    def is_token_expired(self) -> bool:
        """
        Check if stored token is expired

        Returns:
            True if expired or missing, False if still valid
        """
        token_data = self.load_token()

        if not token_data or 'expires_at' not in token_data:
            return True

        expires_at = datetime.fromisoformat(token_data['expires_at'])
        return datetime.now() >= expires_at

    def delete_token(self):
        """Delete stored token file"""
        if self.token_file.exists():
            self.token_file.unlink()

    def get_token_info(self) -> Dict:
        """
        Get information about stored token

        Returns:
            Dictionary with token status information
        """
        token_data = self.load_token()

        if not token_data:
            return {
                'exists': False,
                'expired': True,
                'expires_at': None
            }

        expires_at = datetime.fromisoformat(token_data.get('expires_at', ''))
        is_expired = datetime.now() >= expires_at

        return {
            'exists': True,
            'expired': is_expired,
            'expires_at': expires_at.isoformat(),
            'time_remaining': str(expires_at - datetime.now()) if not is_expired else 'Expired'
        }
