"""
OAuth 2.0 authentication handler for LinkedIn API.
Manages the authorization flow to obtain access tokens.
"""

import webbrowser
from urllib.parse import urlencode, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Dict, Optional
import requests


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """HTTP server handler for OAuth callback"""

    def do_GET(self):
        """Handle OAuth callback GET request"""
        # Parse authorization code from query string
        query = parse_qs(self.path.split('?')[1] if '?' in self.path else '')
        self.server.auth_code = query.get('code', [None])[0]
        self.server.error = query.get('error', [None])[0]

        # Send response
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()

        if self.server.auth_code:
            self.wfile.write(b"""
                <html>
                <body>
                    <h2>Authorization Successful!</h2>
                    <p>You can close this window and return to the application.</p>
                </body>
                </html>
            """)
        else:
            self.wfile.write(b"""
                <html>
                <body>
                    <h2>Authorization Failed</h2>
                    <p>Error: """ + (self.server.error or 'Unknown error').encode() + b"""</p>
                </body>
                </html>
            """)

    def log_message(self, format, *args):
        """Suppress HTTP server logs"""
        pass


class LinkedInOAuthHandler:
    """Handle LinkedIn OAuth 2.0 flow"""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        scopes: Optional[list] = None
    ):
        """
        Initialize OAuth handler

        Args:
            client_id: LinkedIn app client ID
            client_secret: LinkedIn app client secret
            redirect_uri: Redirect URI (must match app settings)
            scopes: List of permission scopes to request
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

        # Default scopes for Member Post Analytics API
        self.scopes = scopes or [
            'r_basicprofile',          # Basic profile access
            'r_member_postAnalytics',  # Post analytics access
            'w_member_social'          # Post management (optional)
        ]

        self.auth_url = 'https://www.linkedin.com/oauth/v2/authorization'
        self.token_url = 'https://www.linkedin.com/oauth/v2/accessToken'

    def get_authorization_url(self, state: str = 'random_state_string') -> str:
        """
        Generate authorization URL for user to visit

        Args:
            state: Random state string for CSRF protection

        Returns:
            Authorization URL
        """
        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'state': state,
            'scope': ' '.join(self.scopes)
        }

        return f"{self.auth_url}?{urlencode(params)}"

    def start_local_server(self, port: int = 8080) -> str:
        """
        Start local HTTP server to receive OAuth callback

        Args:
            port: Port to listen on (default 8080)

        Returns:
            Authorization code

        Raises:
            Exception: If authorization fails
        """
        # Start local server
        server = HTTPServer(('localhost', port), OAuthCallbackHandler)
        server.auth_code = None
        server.error = None

        # Open browser for authorization
        auth_url = self.get_authorization_url()
        print(f"Opening browser for LinkedIn authorization...")
        print(f"If browser doesn't open, visit: {auth_url}")
        webbrowser.open(auth_url)

        # Wait for callback (single request)
        print(f"Waiting for authorization callback on http://localhost:{port}/callback...")
        server.handle_request()

        if server.error:
            raise Exception(f"Authorization failed: {server.error}")

        if not server.auth_code:
            raise Exception("No authorization code received")

        return server.auth_code

    def exchange_code_for_token(self, auth_code: str) -> Dict:
        """
        Exchange authorization code for access token

        Args:
            auth_code: Authorization code from OAuth callback

        Returns:
            Dictionary with access_token, expires_in, and token_type

        Raises:
            requests.RequestException: If token exchange fails
        """
        data = {
            'grant_type': 'authorization_code',
            'code': auth_code,
            'redirect_uri': self.redirect_uri,
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }

        response = requests.post(
            self.token_url,
            data=data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )

        response.raise_for_status()
        return response.json()

    def refresh_access_token(self, refresh_token: str) -> Dict:
        """
        Refresh an expired access token

        Args:
            refresh_token: Refresh token from previous authorization

        Returns:
            Dictionary with new access_token and expires_in

        Raises:
            requests.RequestException: If refresh fails
        """
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token,
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }

        response = requests.post(
            self.token_url,
            data=data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )

        response.raise_for_status()
        return response.json()

    def authorize_interactive(self, port: int = 8080) -> Dict:
        """
        Complete interactive OAuth flow (convenience method)

        Args:
            port: Port for local callback server

        Returns:
            Dictionary with access_token and other token data
        """
        auth_code = self.start_local_server(port)
        return self.exchange_code_for_token(auth_code)
