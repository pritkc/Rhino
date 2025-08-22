"""Analytics service for generating dashboard statistics and metrics."""

from datetime import date, datetime, timedelta
from typing import Any, Dict, List
from uuid import UUID

from sqlalchemy import and_, desc, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models import Application, ApplicationMetric, ApplicationStatus, Email, StatusUpdate, User
from app.schemas import DashboardStats


class AnalyticsService:
    """Service for analytics and metrics calculation."""
    
    async def get_dashboard_stats(self, user_id: UUID, db: AsyncSession) -> DashboardStats:
        """Get comprehensive dashboard statistics for a user."""
        try:
            # Total applications
            total_result = await db.execute(
                select(func.count(Application.application_id))
                .where(Application.user_id == user_id)
            )
            total_applications = total_result.scalar() or 0
            
            # Active applications (not rejected or withdrawn)
            active_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.not_in([
                            ApplicationStatus.REJECTED,
                            ApplicationStatus.WITHDRAWN
                        ])
                    )
                )
            )
            active_applications = active_result.scalar() or 0
            
            # Interviews scheduled
            interviews_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.in_([
                            ApplicationStatus.INTERVIEW_SCHEDULED,
                            ApplicationStatus.INTERVIEW_COMPLETED
                        ])
                    )
                )
            )
            interviews_scheduled = interviews_result.scalar() or 0
            
            # Offers received
            offers_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.in_([
                            ApplicationStatus.OFFER_EXTENDED,
                            ApplicationStatus.ACCEPTED
                        ])
                    )
                )
            )
            offers_received = offers_result.scalar() or 0
            
            # Rejections
            rejections_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status == ApplicationStatus.REJECTED
                    )
                )
            )
            rejections_received = rejections_result.scalar() or 0
            
            # Calculate rates
            rejection_rate = (rejections_received / total_applications * 100) if total_applications > 0 else 0.0
            
            # Response rate (applications that got some response)
            responses_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.not_in([
                            ApplicationStatus.APPLIED,
                            ApplicationStatus.UNDER_REVIEW
                        ])
                    )
                )
            )
            responses = responses_result.scalar() or 0
            response_rate = (responses / total_applications * 100) if total_applications > 0 else 0.0
            
            # Average response time
            avg_response_time = await self._calculate_avg_response_time(user_id, db)
            
            return DashboardStats(
                total_applications=total_applications,
                active_applications=active_applications,
                interviews_scheduled=interviews_scheduled,
                offers_received=offers_received,
                rejection_rate=rejection_rate,
                response_rate=response_rate,
                avg_response_time_days=avg_response_time,
            )
            
        except Exception as e:
            print(f"Error getting dashboard stats: {e}")
            # Return default stats on error
            return DashboardStats(
                total_applications=0,
                active_applications=0,
                interviews_scheduled=0,
                offers_received=0,
                rejection_rate=0.0,
                response_rate=0.0,
                avg_response_time_days=None,
            )
    
    async def _calculate_avg_response_time(self, user_id: UUID, db: AsyncSession) -> float:
        """Calculate average response time in days."""
        try:
            # Get applications with their first status update (excluding initial 'applied')
            result = await db.execute(
                select(
                    Application.application_date,
                    func.min(StatusUpdate.update_date).label('first_response')
                )
                .join(StatusUpdate, Application.application_id == StatusUpdate.application_id)
                .where(
                    and_(
                        Application.user_id == user_id,
                        StatusUpdate.status != ApplicationStatus.APPLIED
                    )
                )
                .group_by(Application.application_id, Application.application_date)
            )
            
            response_times = []
            for app_date, first_response in result:
                if app_date and first_response:
                    # Calculate days between application and first response
                    response_time = (first_response.date() - app_date).days
                    if response_time >= 0:  # Only positive response times
                        response_times.append(response_time)
            
            return sum(response_times) / len(response_times) if response_times else None
            
        except Exception as e:
            print(f"Error calculating avg response time: {e}")
            return None
    
    async def get_recent_activity(
        self, 
        user_id: UUID, 
        db: AsyncSession, 
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get recent activity for the user."""
        try:
            activities = []
            
            # Get recent status updates
            status_updates_result = await db.execute(
                select(StatusUpdate, Application.company_name, Application.job_title)
                .join(Application, StatusUpdate.application_id == Application.application_id)
                .where(Application.user_id == user_id)
                .order_by(desc(StatusUpdate.update_date))
                .limit(limit // 2)
            )
            
            for status_update, company, job_title in status_updates_result:
                activities.append({
                    "type": "status_update",
                    "date": status_update.update_date,
                    "description": f"Status updated to {status_update.status.value} for {job_title} at {company}",
                    "company": company,
                    "job_title": job_title,
                    "status": status_update.status.value,
                })
            
            # Get recent applications
            recent_apps_result = await db.execute(
                select(Application)
                .where(Application.user_id == user_id)
                .order_by(desc(Application.created_at))
                .limit(limit // 2)
            )
            
            for app in recent_apps_result.scalars():
                activities.append({
                    "type": "new_application",
                    "date": app.created_at,
                    "description": f"Applied for {app.job_title} at {app.company_name}",
                    "company": app.company_name,
                    "job_title": app.job_title,
                    "status": app.current_status.value,
                })
            
            # Sort all activities by date
            activities.sort(key=lambda x: x["date"], reverse=True)
            
            return activities[:limit]
            
        except Exception as e:
            print(f"Error getting recent activity: {e}")
            return []
    
    async def update_daily_metrics(self, user_id: UUID, db: AsyncSession):
        """Update daily metrics for a user."""
        try:
            today = date.today()
            
            # Check if metrics already exist for today
            existing_result = await db.execute(
                select(ApplicationMetric).where(
                    and_(
                        ApplicationMetric.user_id == user_id,
                        ApplicationMetric.date_recorded == today
                    )
                )
            )
            
            existing_metric = existing_result.scalar_one_or_none()
            
            # Calculate metrics
            metrics_data = await self._calculate_daily_metrics(user_id, today, db)
            
            if existing_metric:
                # Update existing metrics
                for key, value in metrics_data.items():
                    setattr(existing_metric, key, value)
            else:
                # Create new metrics
                new_metric = ApplicationMetric(
                    user_id=user_id,
                    date_recorded=today,
                    **metrics_data
                )
                db.add(new_metric)
            
            await db.commit()
            
        except Exception as e:
            print(f"Error updating daily metrics for user {user_id}: {e}")
            await db.rollback()
    
    async def _calculate_daily_metrics(
        self, 
        user_id: UUID, 
        target_date: date, 
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Calculate metrics for a specific date."""
        try:
            # Total applications up to this date
            total_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.application_date <= target_date
                    )
                )
            )
            total_applications = total_result.scalar() or 0
            
            # Applications this week
            week_start = target_date - timedelta(days=target_date.weekday())
            week_apps_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.application_date >= week_start,
                        Application.application_date <= target_date
                    )
                )
            )
            applications_this_week = week_apps_result.scalar() or 0
            
            # Interviews scheduled up to this date
            interviews_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.in_([
                            ApplicationStatus.INTERVIEW_SCHEDULED,
                            ApplicationStatus.INTERVIEW_COMPLETED
                        ]),
                        Application.application_date <= target_date
                    )
                )
            )
            interviews_scheduled = interviews_result.scalar() or 0
            
            # Offers received up to this date
            offers_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.in_([
                            ApplicationStatus.OFFER_EXTENDED,
                            ApplicationStatus.ACCEPTED
                        ]),
                        Application.application_date <= target_date
                    )
                )
            )
            offers_received = offers_result.scalar() or 0
            
            # Rejections up to this date
            rejections_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status == ApplicationStatus.REJECTED,
                        Application.application_date <= target_date
                    )
                )
            )
            rejections_received = rejections_result.scalar() or 0
            
            # Response rate
            responses_result = await db.execute(
                select(func.count(Application.application_id))
                .where(
                    and_(
                        Application.user_id == user_id,
                        Application.current_status.not_in([
                            ApplicationStatus.APPLIED,
                            ApplicationStatus.UNDER_REVIEW
                        ]),
                        Application.application_date <= target_date
                    )
                )
            )
            responses = responses_result.scalar() or 0
            response_rate = (responses / total_applications * 100) if total_applications > 0 else 0.0
            
            return {
                "total_applications": total_applications,
                "applications_this_week": applications_this_week,
                "interviews_scheduled": interviews_scheduled,
                "offers_received": offers_received,
                "rejections_received": rejections_received,
                "response_rate": response_rate,
            }
            
        except Exception as e:
            print(f"Error calculating daily metrics: {e}")
            return {
                "total_applications": 0,
                "applications_this_week": 0,
                "interviews_scheduled": 0,
                "offers_received": 0,
                "rejections_received": 0,
                "response_rate": 0.0,
            }
    
    async def get_user_stats(self, user_id: UUID, db: AsyncSession) -> Dict[str, Any]:
        """Get comprehensive user statistics."""
        try:
            # Get basic stats
            dashboard_stats = await self.get_dashboard_stats(user_id, db)
            
            # Get additional stats
            
            # Most active day of week for applications
            day_stats_result = await db.execute(
                select(
                    func.extract('dow', Application.application_date).label('day_of_week'),
                    func.count(Application.application_id).label('count')
                )
                .where(Application.user_id == user_id)
                .group_by('day_of_week')
                .order_by(desc('count'))
            )
            
            day_stats = day_stats_result.first()
            most_active_day = int(day_stats[0]) if day_stats else None
            
            # Day names mapping
            day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
            most_active_day_name = day_names[most_active_day] if most_active_day is not None else None
            
            # Average applications per week
            first_app_result = await db.execute(
                select(func.min(Application.application_date))
                .where(Application.user_id == user_id)
            )
            first_app_date = first_app_result.scalar()
            
            avg_apps_per_week = 0.0
            if first_app_date:
                weeks_active = (date.today() - first_app_date).days / 7
                if weeks_active > 0:
                    avg_apps_per_week = dashboard_stats.total_applications / weeks_active
            
            # Top companies applied to
            top_companies_result = await db.execute(
                select(
                    Application.company_name,
                    func.count(Application.application_id).label('count')
                )
                .where(Application.user_id == user_id)
                .group_by(Application.company_name)
                .order_by(desc('count'))
                .limit(5)
            )
            
            top_companies = [
                {"company": company, "applications": count}
                for company, count in top_companies_result
            ]
            
            return {
                **dashboard_stats.dict(),
                "most_active_day": most_active_day_name,
                "avg_applications_per_week": round(avg_apps_per_week, 1),
                "top_companies": top_companies,
                "weeks_active": round(weeks_active, 1) if first_app_date else 0,
                "first_application_date": first_app_date,
            }
            
        except Exception as e:
            print(f"Error getting user stats: {e}")
            return {
                **DashboardStats().dict(),
                "most_active_day": None,
                "avg_applications_per_week": 0.0,
                "top_companies": [],
                "weeks_active": 0,
                "first_application_date": None,
            }


# Global analytics service instance
analytics_service = AnalyticsService()



