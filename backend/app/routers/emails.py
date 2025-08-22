"""Email router for managing email processing and viewing."""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_async_session
from app.dependencies import get_current_user, get_user_with_valid_token
from app.models import Email, User
from app.schemas import APIResponse, Email as EmailSchema, PaginatedResponse

router = APIRouter()


@router.get("/", response_model=PaginatedResponse)
async def get_emails(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    application_id: Optional[UUID] = Query(None),
    email_type: Optional[str] = Query(None),
    processed_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get user's emails with filtering and pagination."""
    try:
        # Build query
        query = select(Email).where(Email.user_id == current_user.user_id)
        
        # Apply filters
        if application_id:
            query = query.where(Email.application_id == application_id)
        if email_type:
            query = query.where(Email.email_type == email_type)
        if processed_only:
            query = query.where(Email.is_processed == True)
        
        # Order by received date
        query = query.order_by(desc(Email.received_at))
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        # Execute query
        result = await db.execute(query)
        emails = result.scalars().all()
        
        return PaginatedResponse(
            items=[EmailSchema.from_orm(email) for email in emails],
            total=total,
            page=page,
            per_page=per_page,
            pages=(total + per_page - 1) // per_page,
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get emails: {str(e)}"
        )


@router.get("/{email_id}", response_model=EmailSchema)
async def get_email(
    email_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get a specific email."""
    try:
        result = await db.execute(
            select(Email).where(
                and_(
                    Email.email_id == email_id,
                    Email.user_id == current_user.user_id,
                )
            )
        )
        
        email = result.scalar_one_or_none()
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found"
            )
        
        return EmailSchema.from_orm(email)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get email: {str(e)}"
        )


@router.post("/sync", response_model=APIResponse)
async def sync_emails(
    user_and_token: tuple[User, str] = Depends(get_user_with_valid_token),
    db: AsyncSession = Depends(get_async_session),
):
    """Manually trigger email synchronization."""
    try:
        user, access_token = user_and_token
        
        # Import here to avoid circular imports
        from app.services.email_service import email_service
        
        # Trigger email sync task
        from app.celery_app import sync_user_emails
        task = sync_user_emails.delay(str(user.user_id))
        
        return APIResponse(
            success=True,
            message="Email synchronization started",
            data={"task_id": task.id}
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync emails: {str(e)}"
        )


@router.post("/{email_id}/reprocess", response_model=APIResponse)
async def reprocess_email(
    email_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Reprocess a specific email with AI extraction."""
    try:
        result = await db.execute(
            select(Email).where(
                and_(
                    Email.email_id == email_id,
                    Email.user_id == current_user.user_id,
                )
            )
        )
        
        email = result.scalar_one_or_none()
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found"
            )
        
        # Import here to avoid circular imports
        from app.celery_app import process_email
        task = process_email.delay(str(email.email_id))
        
        return APIResponse(
            success=True,
            message="Email reprocessing started",
            data={"task_id": task.id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reprocess email: {str(e)}"
        )


@router.get("/unprocessed/count")
async def get_unprocessed_email_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get count of unprocessed emails."""
    try:
        result = await db.execute(
            select(func.count()).where(
                and_(
                    Email.user_id == current_user.user_id,
                    Email.is_processed == False,
                )
            )
        )
        
        count = result.scalar()
        
        return {"unprocessed_count": count}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get unprocessed count: {str(e)}"
        )


@router.delete("/{email_id}", response_model=APIResponse)
async def delete_email(
    email_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Delete a specific email."""
    try:
        result = await db.execute(
            select(Email).where(
                and_(
                    Email.email_id == email_id,
                    Email.user_id == current_user.user_id,
                )
            )
        )
        
        email = result.scalar_one_or_none()
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found"
            )
        
        await db.delete(email)
        await db.commit()
        
        return APIResponse(
            success=True,
            message="Email deleted successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete email: {str(e)}"
        )



