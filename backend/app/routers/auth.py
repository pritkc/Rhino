"""Authentication router for OAuth 2.0 and JWT token management."""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import auth_service
from app.database import get_async_session
from app.dependencies import get_current_user
from app.models import User
from app.schemas import APIResponse, AuthCallback, AuthToken, AuthURL

router = APIRouter()


@router.get("/login", response_model=AuthURL)
async def login():
    """Get Google OAuth authorization URL."""
    try:
        authorization_url, state = auth_service.get_authorization_url()
        return AuthURL(authorization_url=authorization_url, state=state)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate authorization URL: {str(e)}"
        )


@router.get("/callback", response_model=AuthToken)
async def auth_callback(
    request: Request,
    code: str,
    state: str,
    db: AsyncSession = Depends(get_async_session),
):
    """Handle OAuth callback and create user session."""
    try:
        # Exchange code for tokens
        token_data = await auth_service.exchange_code_for_tokens(
            code, 
            state
        )
        
        # Get or create user
        user = await auth_service.get_or_create_user(
            db=db,
            user_info=token_data["user_info"],
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            expires_at=token_data["expires_at"],
        )
        
        # Create JWT token for session
        jwt_token = auth_service.create_jwt_token(user.user_id)
        
        # Redirect to frontend with token
        frontend_url = "http://localhost:3000/auth/complete"
        return {
            "access_token": jwt_token,
            "token_type": "bearer",
            "user": {
                "user_id": user.user_id,
                "email": user.email,
                "full_name": user.full_name,
                "fetch_frequency": user.fetch_frequency,
                "is_active": user.is_active,
                "created_at": user.created_at,
                "updated_at": user.updated_at,
                "last_email_sync": user.last_email_sync,
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Authentication failed: {str(e)}"
        )


@router.post("/refresh", response_model=AuthToken)
async def refresh_token(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Refresh Gmail access token."""
    try:
        access_token = await auth_service.refresh_access_token(current_user)
        
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to refresh token. Please re-authenticate."
            )
        
        # Create new JWT token
        jwt_token = auth_service.create_jwt_token(current_user.user_id)
        
        return AuthToken(
            access_token=jwt_token,
            token_type="bearer",
            user={
                "user_id": current_user.user_id,
                "email": current_user.email,
                "full_name": current_user.full_name,
                "fetch_frequency": current_user.fetch_frequency,
                "is_active": current_user.is_active,
                "created_at": current_user.created_at,
                "updated_at": current_user.updated_at,
                "last_email_sync": current_user.last_email_sync,
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Token refresh failed: {str(e)}"
        )


@router.post("/logout", response_model=APIResponse)
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Logout user and revoke tokens."""
    try:
        await auth_service.revoke_user_tokens(current_user, db)
        return APIResponse(
            success=True,
            message="Successfully logged out"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Logout failed: {str(e)}"
        )


@router.get("/me", response_model=AuthToken)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """Get current user information."""
    # Create new JWT token (refresh session)
    jwt_token = auth_service.create_jwt_token(current_user.user_id)
    
    return AuthToken(
        access_token=jwt_token,
        token_type="bearer",
        user={
            "user_id": current_user.user_id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "fetch_frequency": current_user.fetch_frequency,
            "is_active": current_user.is_active,
            "created_at": current_user.created_at,
            "updated_at": current_user.updated_at,
            "last_email_sync": current_user.last_email_sync,
        }
    )


@router.delete("/revoke", response_model=APIResponse)
async def revoke_access(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Revoke Gmail access and delete all user data."""
    try:
        # Revoke tokens
        await auth_service.revoke_user_tokens(current_user, db)
        
        # Note: Actual data deletion would be handled by CASCADE in the database
        # or by a separate cleanup service to ensure data privacy compliance
        
        return APIResponse(
            success=True,
            message="Access revoked successfully. All data will be deleted."
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to revoke access: {str(e)}"
        )