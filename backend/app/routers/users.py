"""User management router."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_async_session
from app.dependencies import get_current_user
from app.models import User, UserPreference
from app.schemas import APIResponse, UserPreference as UserPreferenceSchema, UserPreferenceUpdate, UserUpdate

router = APIRouter()


@router.get("/profile")
async def get_user_profile(
    current_user: User = Depends(get_current_user),
):
    """Get current user profile."""
    return {
        "user_id": current_user.user_id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "fetch_frequency": current_user.fetch_frequency,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at,
        "updated_at": current_user.updated_at,
        "last_email_sync": current_user.last_email_sync,
    }


@router.put("/profile", response_model=APIResponse)
async def update_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Update current user profile."""
    try:
        # Update user fields
        if user_update.full_name is not None:
            current_user.full_name = user_update.full_name
        if user_update.fetch_frequency is not None:
            current_user.fetch_frequency = user_update.fetch_frequency
        
        await db.commit()
        await db.refresh(current_user)
        
        return APIResponse(
            success=True,
            message="Profile updated successfully",
            data={
                "user_id": current_user.user_id,
                "email": current_user.email,
                "full_name": current_user.full_name,
                "fetch_frequency": current_user.fetch_frequency,
                "updated_at": current_user.updated_at,
            }
        )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update profile: {str(e)}"
        )


@router.get("/preferences", response_model=UserPreferenceSchema)
async def get_user_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get user preferences."""
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == current_user.user_id)
    )
    preferences = result.scalar_one_or_none()
    
    if not preferences:
        # Create default preferences
        preferences = UserPreference(user_id=current_user.user_id)
        db.add(preferences)
        await db.commit()
        await db.refresh(preferences)
    
    return preferences


@router.put("/preferences", response_model=APIResponse)
async def update_user_preferences(
    preference_update: UserPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Update user preferences."""
    try:
        result = await db.execute(
            select(UserPreference).where(UserPreference.user_id == current_user.user_id)
        )
        preferences = result.scalar_one_or_none()
        
        if not preferences:
            # Create new preferences
            preferences = UserPreference(user_id=current_user.user_id)
            db.add(preferences)
        
        # Update fields
        if preference_update.dashboard_layout is not None:
            preferences.dashboard_layout = preference_update.dashboard_layout
        if preference_update.default_filters is not None:
            preferences.default_filters = preference_update.default_filters
        if preference_update.notification_settings is not None:
            preferences.notification_settings = preference_update.notification_settings
        if preference_update.theme is not None:
            preferences.theme = preference_update.theme
        if preference_update.timezone is not None:
            preferences.timezone = preference_update.timezone
        
        await db.commit()
        await db.refresh(preferences)
        
        return APIResponse(
            success=True,
            message="Preferences updated successfully",
            data={
                "preference_id": preferences.preference_id,
                "dashboard_layout": preferences.dashboard_layout,
                "theme": preferences.theme,
                "timezone": preferences.timezone,
                "updated_at": preferences.updated_at,
            }
        )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update preferences: {str(e)}"
        )


@router.delete("/account", response_model=APIResponse)
async def delete_user_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Delete user account and all associated data."""
    try:
        # The CASCADE delete will handle all related data
        await db.delete(current_user)
        await db.commit()
        
        return APIResponse(
            success=True,
            message="Account deleted successfully"
        )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete account: {str(e)}"
        )


@router.get("/stats")
async def get_user_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get user statistics."""
    try:
        # Import here to avoid circular imports
        from app.services.analytics_service import analytics_service
        
        stats = await analytics_service.get_user_stats(current_user.user_id, db)
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get user stats: {str(e)}"
        )



