"""Authentication service for OAuth 2.0 and JWT token management."""

import json
from datetime import datetime, timedelta
from typing import Optional

import httpx
from cryptography.fernet import Fernet
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.config import GMAIL_SCOPES, GOOGLE_OAUTH_CONFIG, settings
from app.models import User


class AuthService:
    """Service for handling authentication and token management."""
    
    def __init__(self):
        # Generate a proper Fernet key from the encryption key
        import base64
        key = base64.urlsafe_b64encode(settings.encryption_key.encode()[:32].ljust(32, b'0'))
        self.fernet = Fernet(key)
        
    def create_oauth_flow(self, state: Optional[str] = None) -> Flow:
        """Create OAuth flow for Google authentication."""
        flow = Flow.from_client_config(
            GOOGLE_OAUTH_CONFIG,
            scopes=GMAIL_SCOPES,
            state=state
        )
        flow.redirect_uri = settings.google_redirect_uri
        return flow
    
    def get_authorization_url(self) -> tuple[str, str]:
        """Get authorization URL and state for OAuth flow."""
        flow = self.create_oauth_flow()
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'  # Force consent to get refresh token
        )
        return authorization_url, state
    
    async def exchange_code_for_tokens(self, code: str, state: str) -> dict:
        """Exchange authorization code for tokens."""
        flow = self.create_oauth_flow(state)
        flow.fetch_token(code=code)
        
        credentials = flow.credentials
        
        # Get user info
        user_info = await self._get_user_info(credentials.token)
        
        return {
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "expires_at": credentials.expiry,
            "user_info": user_info,
        }
    
    async def _get_user_info(self, access_token: str) -> dict:
        """Get user information from Google API."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            return response.json()
    
    def encrypt_token(self, token: str) -> str:
        """Encrypt token for storage."""
        return self.fernet.encrypt(token.encode()).decode()
    
    def decrypt_token(self, encrypted_token: str) -> str:
        """Decrypt token from storage."""
        return self.fernet.decrypt(encrypted_token.encode()).decode()
    
    async def refresh_access_token(self, user: User) -> Optional[str]:
        """Refresh access token using refresh token."""
        if not user.refresh_token:
            return None
        
        try:
            refresh_token = self.decrypt_token(user.refresh_token)
            
            credentials = Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=settings.google_client_id,
                client_secret=settings.google_client_secret,
            )
            
            credentials.refresh(Request())
            
            # Update user tokens
            user.oauth_token = self.encrypt_token(credentials.token)
            user.token_expires_at = credentials.expiry
            
            return credentials.token
            
        except Exception as e:
            print(f"Error refreshing token: {e}")
            return None
    
    async def get_valid_access_token(self, user: User, db: AsyncSession) -> Optional[str]:
        """Get valid access token, refreshing if necessary."""
        if not user.oauth_token:
            return None
        
        # Check if token is expired
        if user.token_expires_at and user.token_expires_at <= datetime.utcnow():
            # Try to refresh
            new_token = await self.refresh_access_token(user)
            if new_token:
                await db.commit()
                return new_token
            else:
                return None
        
        # Token is still valid
        return self.decrypt_token(user.oauth_token)
    
    def create_jwt_token(self, user_id: str) -> str:
        """Create JWT token for user session."""
        expire = datetime.utcnow() + timedelta(hours=settings.jwt_expiration_hours)
        to_encode = {
            "user_id": str(user_id),
            "exp": expire,
            "iat": datetime.utcnow(),
        }
        return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    
    def verify_jwt_token(self, token: str) -> Optional[str]:
        """Verify JWT token and return user ID."""
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            user_id = payload.get("user_id")
            return user_id
        except JWTError:
            return None
    
    async def get_or_create_user(
        self, 
        db: AsyncSession, 
        user_info: dict, 
        access_token: str, 
        refresh_token: str, 
        expires_at: datetime
    ) -> User:
        """Get existing user or create new one."""
        # Check if user exists
        result = await db.execute(
            select(User).where(User.email == user_info["email"])
        )
        user = result.scalar_one_or_none()
        
        if user:
            # Update existing user tokens
            user.oauth_token = self.encrypt_token(access_token)
            user.refresh_token = self.encrypt_token(refresh_token) if refresh_token else None
            user.token_expires_at = expires_at
            user.full_name = user_info.get("name", user.full_name)
            user.is_active = True
        else:
            # Create new user
            user = User(
                email=user_info["email"],
                full_name=user_info.get("name"),
                oauth_token=self.encrypt_token(access_token),
                refresh_token=self.encrypt_token(refresh_token) if refresh_token else None,
                token_expires_at=expires_at,
            )
            db.add(user)
        
        await db.commit()
        await db.refresh(user)
        return user
    
    async def revoke_user_tokens(self, user: User, db: AsyncSession):
        """Revoke user's OAuth tokens."""
        if user.oauth_token:
            try:
                access_token = self.decrypt_token(user.oauth_token)
                
                # Revoke token with Google
                async with httpx.AsyncClient() as client:
                    await client.post(
                        f"https://oauth2.googleapis.com/revoke?token={access_token}"
                    )
            except Exception as e:
                print(f"Error revoking token: {e}")
        
        # Clear tokens from database
        user.oauth_token = None
        user.refresh_token = None
        user.token_expires_at = None
        user.is_active = False
        
        await db.commit()


# Global auth service instance
auth_service = AuthService()
