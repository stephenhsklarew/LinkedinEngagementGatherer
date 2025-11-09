"""
Factory for creating LinkedIn API clients.
Automatically selects mock or real client based on configuration.
"""

from typing import Dict
from .base_client import LinkedInAPIClient
from .mock_client import MockLinkedInClient
from .linkedin_client import RealLinkedInClient


def create_linkedin_client(config: Dict, access_token: str = None) -> LinkedInAPIClient:
    """
    Create appropriate LinkedIn API client based on configuration

    Args:
        config: Configuration dictionary
        access_token: OAuth access token (required for live mode)

    Returns:
        LinkedInAPIClient instance (either Mock or Real)

    Raises:
        ValueError: If access_token is missing in live mode
    """
    mode = config.get('api', {}).get('mode', 'mock')

    if mode == 'mock':
        return MockLinkedInClient(config)
    elif mode == 'live':
        if not access_token:
            raise ValueError(
                "access_token is required for live mode. "
                "Either provide it or switch to mock mode in config.yaml"
            )
        return RealLinkedInClient(config, access_token)
    else:
        raise ValueError(f"Invalid API mode: {mode}. Must be 'mock' or 'live'")
