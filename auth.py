"""
EVE Online SSO OAuth2 Authentication
"""
import httpx
import base64
from typing import Optional, Dict
from datetime import datetime, timedelta
from jose import jwt, JWTError
from config import settings
import secrets


class TokenManager:
    """Manages OAuth2 tokens for EVE SSO"""

    def __init__(self):
        self.tokens: Dict[str, Dict] = {}  # In-memory storage (use database in production)

    def store_token(self, user_id: str, token_data: Dict) -> None:
        """Store access token with expiry"""
        self.tokens[user_id] = {
            "access_token": token_data["access_token"],
            "refresh_token": token_data.get("refresh_token"),
            "expires_at": datetime.utcnow() + timedelta(seconds=token_data.get("expires_in", 1200)),
            "token_type": token_data.get("token_type", "Bearer"),
        }

    def get_token(self, user_id: str) -> Optional[str]:
        """Get valid access token, refresh if needed"""
        if user_id not in self.tokens:
            return None

        token_info = self.tokens[user_id]

        # Check if token is expired
        if datetime.utcnow() >= token_info["expires_at"]:
            # Token expired, would need to refresh (implement refresh logic)
            return None

        return token_info["access_token"]

    def clear_token(self, user_id: str) -> None:
        """Clear stored token"""
        if user_id in self.tokens:
            del self.tokens[user_id]


class EVEAuth:
    """EVE Online SSO Authentication Handler"""

    def __init__(self):
        self.client_id = settings.eve_client_id
        self.client_secret = settings.eve_client_secret
        self.callback_url = settings.eve_callback_url
        self.sso_url = settings.eve_sso_url
        self.token_manager = TokenManager()

        # OAuth2 endpoints
        self.authorize_url = f"{self.sso_url}/v2/oauth/authorize"
        self.token_url = f"{self.sso_url}/v2/oauth/token"
        self.jwks_url = f"{self.sso_url}/oauth/jwks"

        # Required scopes for structure market access
        self.scopes = [
            "esi-markets.structure_markets.v1",
            "esi-universe.read_structures.v1",
        ]

    def get_authorization_url(self, state: Optional[str] = None) -> tuple[str, str]:
        """
        Generate EVE SSO authorization URL

        Returns:
            Tuple of (authorization_url, state)
        """
        if not state:
            state = secrets.token_urlsafe(32)

        params = {
            "response_type": "code",
            "redirect_uri": self.callback_url,
            "client_id": self.client_id,
            "scope": " ".join(self.scopes),
            "state": state,
        }

        # Build URL
        param_string = "&".join([f"{k}={v}" for k, v in params.items()])
        auth_url = f"{self.authorize_url}?{param_string}"

        return auth_url, state

    async def exchange_code_for_token(self, code: str) -> Dict:
        """
        Exchange authorization code for access token

        Args:
            code: Authorization code from callback

        Returns:
            Token response containing access_token, refresh_token, etc.
        """
        # Prepare Basic Auth header
        credentials = f"{self.client_id}:{self.client_secret}"
        b64_credentials = base64.b64encode(credentials.encode()).decode()

        headers = {
            "Authorization": f"Basic {b64_credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Host": "login.eveonline.com",
        }

        data = {
            "grant_type": "authorization_code",
            "code": code,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                headers=headers,
                data=data,
            )
            response.raise_for_status()
            return response.json()

    async def verify_token(self, access_token: str) -> Dict:
        """
        Verify JWT token and extract character information

        Args:
            access_token: JWT access token

        Returns:
            Decoded token payload with character info
        """
        async with httpx.AsyncClient() as client:
            # Get JWKs for verification
            jwks_response = await client.get(self.jwks_url)
            jwks = jwks_response.json()

            # Decode and verify token
            try:
                # EVE tokens are JWTs, verify using JWKS
                payload = jwt.decode(
                    access_token,
                    jwks,
                    algorithms=["RS256"],
                    options={"verify_aud": False}  # EVE tokens don't have aud claim
                )
                return payload
            except JWTError as e:
                raise ValueError(f"Invalid token: {e}")

    async def get_character_info(self, access_token: str) -> Dict:
        """
        Get character information from verified token

        Args:
            access_token: Valid access token

        Returns:
            Character information (character_id, character_name, etc.)
        """
        payload = await self.verify_token(access_token)

        return {
            "character_id": payload.get("sub", "").split(":")[-1],
            "character_name": payload.get("name"),
            "owner": payload.get("owner"),
            "scopes": payload.get("scp", []),
        }

    async def refresh_access_token(self, refresh_token: str) -> Dict:
        """
        Refresh an expired access token

        Args:
            refresh_token: Refresh token from initial auth

        Returns:
            New token response
        """
        credentials = f"{self.client_id}:{self.client_secret}"
        b64_credentials = base64.b64encode(credentials.encode()).decode()

        headers = {
            "Authorization": f"Basic {b64_credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                headers=headers,
                data=data,
            )
            response.raise_for_status()
            return response.json()


# Global auth instance
eve_auth = EVEAuth()
