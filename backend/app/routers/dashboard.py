"""Dashboard router for analytics and overview data."""

from datetime import date, datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_async_session
from app.dependencies import get_current_user
from app.models import Application, ApplicationMetric, ApplicationStatus, Email, User
from app.schemas import APIResponse, DashboardData, DashboardFilters, DashboardStats, ExportRequest

router = APIRouter()


@router.get("/", response_model=DashboardData)
async def get_dashboard_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get comprehensive dashboard data."""
    try:
        # Import here to avoid circular imports
        from app.services.analytics_service import analytics_service
        
        # Get dashboard stats
        stats = await analytics_service.get_dashboard_stats(current_user.user_id, db)
        
        # Get recent applications (last 20)
        recent_apps_result = await db.execute(
            select(Application)
            .where(Application.user_id == current_user.user_id)
            .order_by(desc(Application.updated_at))
            .limit(20)
        )
        recent_applications = recent_apps_result.scalars().all()
        
        # Get metrics for the last 30 days
        thirty_days_ago = date.today() - timedelta(days=30)
        metrics_result = await db.execute(
            select(ApplicationMetric)
            .where(
                and_(
                    ApplicationMetric.user_id == current_user.user_id,
                    ApplicationMetric.date_recorded >= thirty_days_ago,
                )
            )
            .order_by(ApplicationMetric.date_recorded)
        )
        metrics = metrics_result.scalars().all()
        
        # Get recent activity (status updates, new applications)
        recent_activity = await analytics_service.get_recent_activity(current_user.user_id, db)
        
        return DashboardData(
            stats=stats,
            applications=[
                {
                    "application_id": app.application_id,
                    "company_name": app.company_name,
                    "job_title": app.job_title,
                    "current_status": app.current_status,
                    "application_date": app.application_date,
                    "updated_at": app.updated_at,
                    "location_city": app.location_city,
                    "location_remote": app.location_remote,
                    "status_updates": [],
                    "key_dates": [],
                    "contacts": [],
                    "email_count": 0,
                }
                for app in recent_applications
            ],
            metrics=[
                {
                    "metric_id": metric.metric_id,
                    "user_id": metric.user_id,
                    "date_recorded": metric.date_recorded,
                    "total_applications": metric.total_applications,
                    "applications_this_week": metric.applications_this_week,
                    "interviews_scheduled": metric.interviews_scheduled,
                    "offers_received": metric.offers_received,
                    "rejections_received": metric.rejections_received,
                    "response_rate": metric.response_rate,
                    "created_at": metric.created_at,
                }
                for metric in metrics
            ],
            recent_activity=recent_activity,
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard data: {str(e)}"
        )


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get dashboard statistics."""
    try:
        # Import here to avoid circular imports
        from app.services.analytics_service import analytics_service
        
        stats = await analytics_service.get_dashboard_stats(current_user.user_id, db)
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard stats: {str(e)}"
        )


@router.get("/metrics")
async def get_metrics(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get application metrics for specified number of days."""
    try:
        start_date = date.today() - timedelta(days=days)
        
        result = await db.execute(
            select(ApplicationMetric)
            .where(
                and_(
                    ApplicationMetric.user_id == current_user.user_id,
                    ApplicationMetric.date_recorded >= start_date,
                )
            )
            .order_by(ApplicationMetric.date_recorded)
        )
        
        metrics = result.scalars().all()
        
        return {
            "metrics": [
                {
                    "date": metric.date_recorded,
                    "total_applications": metric.total_applications,
                    "applications_this_week": metric.applications_this_week,
                    "interviews_scheduled": metric.interviews_scheduled,
                    "offers_received": metric.offers_received,
                    "rejections_received": metric.rejections_received,
                    "response_rate": float(metric.response_rate) if metric.response_rate else 0.0,
                }
                for metric in metrics
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get metrics: {str(e)}"
        )


@router.get("/analytics/status-breakdown")
async def get_status_breakdown(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get breakdown of applications by status."""
    try:
        result = await db.execute(
            select(
                Application.current_status,
                func.count(Application.application_id).label("count")
            )
            .where(Application.user_id == current_user.user_id)
            .group_by(Application.current_status)
        )
        
        breakdown = result.all()
        
        return {
            "status_breakdown": [
                {"status": status, "count": count}
                for status, count in breakdown
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get status breakdown: {str(e)}"
        )


@router.get("/analytics/companies")
async def get_top_companies(
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get top companies by application count."""
    try:
        result = await db.execute(
            select(
                Application.company_name,
                func.count(Application.application_id).label("count")
            )
            .where(Application.user_id == current_user.user_id)
            .group_by(Application.company_name)
            .order_by(desc("count"))
            .limit(limit)
        )
        
        companies = result.all()
        
        return {
            "top_companies": [
                {"company": company, "applications": count}
                for company, count in companies
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get top companies: {str(e)}"
        )


@router.get("/analytics/timeline")
async def get_application_timeline(
    months: int = Query(6, ge=1, le=24),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get application timeline data."""
    try:
        start_date = date.today() - timedelta(days=months * 30)
        
        result = await db.execute(
            select(
                func.date_trunc('month', Application.application_date).label('month'),
                func.count(Application.application_id).label('count')
            )
            .where(
                and_(
                    Application.user_id == current_user.user_id,
                    Application.application_date >= start_date,
                )
            )
            .group_by('month')
            .order_by('month')
        )
        
        timeline = result.all()
        
        return {
            "timeline": [
                {"month": month.strftime("%Y-%m"), "applications": count}
                for month, count in timeline
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get timeline: {str(e)}"
        )


@router.post("/export", response_model=APIResponse)
async def export_data(
    export_request: ExportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Export application data in specified format."""
    try:
        # Import here to avoid circular imports
        from app.services.export_service import export_service
        
        # Generate export file
        file_path = await export_service.export_applications(
            user_id=current_user.user_id,
            format=export_request.format,
            filters=export_request.filters,
            fields=export_request.fields,
            db=db,
        )
        
        return APIResponse(
            success=True,
            message="Export completed successfully",
            data={"file_path": file_path}
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export data: {str(e)}"
        )


@router.get("/recent-activity")
async def get_recent_activity(
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Get recent activity feed."""
    try:
        # Import here to avoid circular imports
        from app.services.analytics_service import analytics_service
        
        activity = await analytics_service.get_recent_activity(
            current_user.user_id, 
            db, 
            limit=limit
        )
        
        return {"recent_activity": activity}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get recent activity: {str(e)}"
        )



