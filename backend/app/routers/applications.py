"""Applications router for managing job applications."""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, desc, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.dependencies import get_current_user
from app.models import Application, Contact, KeyDate, StatusUpdate, User
from app.schemas import (
    APIResponse,
    Application as ApplicationSchema,
    ApplicationCreate,
    ApplicationUpdate,
    ApplicationWithDetails,
    BulkDeleteRequest,
    BulkStatusUpdate,
    ContactCreate,
    KeyDateCreate,
    PaginatedResponse,
    SearchRequest,
    StatusUpdateCreate,
)

router = APIRouter()


@router.get("/", response_model=PaginatedResponse)
async def get_applications(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort_by: str = Query("updated_at"),
    sort_order: str = Query("desc"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get user's job applications with filtering and pagination."""
    try:
        # Build query
        query = select(Application).where(Application.user_id == current_user.user_id)
        
        # Apply filters
        if status:
            query = query.where(Application.current_status == status)
        if company:
            query = query.where(Application.company_name.ilike(f"%{company}%"))
        if search:
            search_filter = or_(
                Application.company_name.ilike(f"%{search}%"),
                Application.job_title.ilike(f"%{search}%"),
                Application.notes.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
        
        # Apply sorting
        sort_column = getattr(Application, sort_by, Application.updated_at)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(sort_column)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        # Execute query
        result = await db.execute(query)
        applications = result.scalars().all()
        
        return PaginatedResponse(
            items=[ApplicationSchema.from_orm(app) for app in applications],
            total=total,
            page=page,
            per_page=per_page,
            pages=(total + per_page - 1) // per_page,
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get applications: {str(e)}"
        )


@router.post("/", response_model=ApplicationSchema)
async def create_application(
    application_data: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Create a new job application."""
    try:
        # Check for duplicate
        existing = await db.execute(
            select(Application).where(
                and_(
                    Application.user_id == current_user.user_id,
                    Application.company_name == application_data.company_name,
                    Application.job_title == application_data.job_title,
                    Application.application_date == application_data.application_date,
                )
            )
        )
        
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Application already exists for this company, position, and date"
            )
        
        # Create application
        application = Application(
            user_id=current_user.user_id,
            **application_data.dict()
        )
        
        db.add(application)
        await db.commit()
        await db.refresh(application)
        
        return ApplicationSchema.from_orm(application)
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create application: {str(e)}"
        )


@router.get("/{application_id}", response_model=ApplicationWithDetails)
async def get_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get a specific application with all details."""
    try:
        result = await db.execute(
            select(Application)
            .options(
                selectinload(Application.status_updates),
                selectinload(Application.key_dates),
                selectinload(Application.contacts),
            )
            .where(
                and_(
                    Application.application_id == application_id,
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        application = result.scalar_one_or_none()
        
        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        # Get email count
        email_count_result = await db.execute(
            select(func.count()).where(
                and_(
                    Application.emails.property.mapper.class_.application_id == application_id,
                    Application.emails.property.mapper.class_.user_id == current_user.user_id,
                )
            )
        )
        email_count = email_count_result.scalar() or 0
        
        return ApplicationWithDetails(
            **ApplicationSchema.from_orm(application).dict(),
            status_updates=[su for su in application.status_updates],
            key_dates=[kd for kd in application.key_dates],
            contacts=[c for c in application.contacts],
            email_count=email_count,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get application: {str(e)}"
        )


@router.put("/{application_id}", response_model=ApplicationSchema)
async def update_application(
    application_id: UUID,
    application_update: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Update a job application."""
    try:
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id == application_id,
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        application = result.scalar_one_or_none()
        
        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        # Update fields
        update_data = application_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(application, field, value)
        
        await db.commit()
        await db.refresh(application)
        
        return ApplicationSchema.from_orm(application)
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update application: {str(e)}"
        )


@router.delete("/{application_id}", response_model=APIResponse)
async def delete_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Delete a job application."""
    try:
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id == application_id,
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        application = result.scalar_one_or_none()
        
        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        await db.delete(application)
        await db.commit()
        
        return APIResponse(
            success=True,
            message="Application deleted successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete application: {str(e)}"
        )


@router.post("/{application_id}/status", response_model=APIResponse)
async def add_status_update(
    application_id: UUID,
    status_data: StatusUpdateCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Add a status update to an application."""
    try:
        # Verify application ownership
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id == application_id,
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        application = result.scalar_one_or_none()
        
        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        # Create status update
        status_update = StatusUpdate(
            application_id=application_id,
            status=status_data.status,
            notes=status_data.notes,
            created_by=status_data.created_by,
        )
        
        # Update application current status
        application.current_status = status_data.status
        
        db.add(status_update)
        await db.commit()
        
        return APIResponse(
            success=True,
            message="Status update added successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add status update: {str(e)}"
        )


@router.post("/{application_id}/dates", response_model=APIResponse)
async def add_key_date(
    application_id: UUID,
    date_data: KeyDateCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Add a key date to an application."""
    try:
        # Verify application ownership
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id == application_id,
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        # Create key date
        key_date = KeyDate(
            application_id=application_id,
            **date_data.dict(exclude={"application_id"})
        )
        
        db.add(key_date)
        await db.commit()
        
        return APIResponse(
            success=True,
            message="Key date added successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add key date: {str(e)}"
        )


@router.post("/{application_id}/contacts", response_model=APIResponse)
async def add_contact(
    application_id: UUID,
    contact_data: ContactCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Add a contact to an application."""
    try:
        # Verify application ownership
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id == application_id,
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        # Create contact
        contact = Contact(
            application_id=application_id,
            **contact_data.dict(exclude={"application_id"})
        )
        
        db.add(contact)
        await db.commit()
        
        return APIResponse(
            success=True,
            message="Contact added successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add contact: {str(e)}"
        )


@router.post("/bulk/status", response_model=APIResponse)
async def bulk_update_status(
    bulk_update: BulkStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Bulk update status for multiple applications."""
    try:
        # Verify all applications belong to user
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id.in_(bulk_update.application_ids),
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        applications = result.scalars().all()
        
        if len(applications) != len(bulk_update.application_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Some applications not found"
            )
        
        # Update all applications
        for application in applications:
            application.current_status = bulk_update.status
            
            # Create status update record
            status_update = StatusUpdate(
                application_id=application.application_id,
                status=bulk_update.status,
                notes=bulk_update.notes,
                created_by="user",
            )
            db.add(status_update)
        
        await db.commit()
        
        return APIResponse(
            success=True,
            message=f"Updated {len(applications)} applications"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to bulk update: {str(e)}"
        )


@router.delete("/bulk", response_model=APIResponse)
async def bulk_delete_applications(
    bulk_delete: BulkDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Bulk delete multiple applications."""
    try:
        # Verify all applications belong to user
        result = await db.execute(
            select(Application).where(
                and_(
                    Application.application_id.in_(bulk_delete.application_ids),
                    Application.user_id == current_user.user_id,
                )
            )
        )
        
        applications = result.scalars().all()
        
        if len(applications) != len(bulk_delete.application_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Some applications not found"
            )
        
        # Delete all applications
        for application in applications:
            await db.delete(application)
        
        await db.commit()
        
        return APIResponse(
            success=True,
            message=f"Deleted {len(applications)} applications"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to bulk delete: {str(e)}"
        )



