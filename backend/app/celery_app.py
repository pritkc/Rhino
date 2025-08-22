"""Celery application configuration and tasks."""

import asyncio
from datetime import datetime, timedelta
from typing import List
from uuid import UUID

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.auth import auth_service
from app.config import settings
from app.database import AsyncSessionLocal
from app.models import Application, Email, FetchFrequency, User
from app.services.ai_service import ai_service
from app.services.email_service import email_service

# Create Celery app
celery_app = Celery(
    "rhino",
    broker=settings.rabbitmq_url,
    backend=settings.redis_url,
    include=["app.celery_app"],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,  # 1 hour
)

# Periodic tasks schedule
celery_app.conf.beat_schedule = {
    "sync-all-users-emails": {
        "task": "app.celery_app.sync_all_users_emails",
        "schedule": crontab(minute=0),  # Every hour
    },
    "process-unprocessed-emails": {
        "task": "app.celery_app.process_unprocessed_emails",
        "schedule": crontab(minute=30),  # Every hour at 30 minutes
    },
    "update-application-metrics": {
        "task": "app.celery_app.update_application_metrics",
        "schedule": crontab(hour=1, minute=0),  # Daily at 1 AM
    },
    "cleanup-old-data": {
        "task": "app.celery_app.cleanup_old_data",
        "schedule": crontab(hour=2, minute=0),  # Daily at 2 AM
    },
}


async def get_db_session() -> AsyncSession:
    """Get async database session for tasks."""
    return AsyncSessionLocal()


def run_async(coro):
    """Run async function in sync context."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(coro)


@celery_app.task(bind=True, max_retries=3)
def sync_user_emails(self, user_id: str):
    """Sync emails for a specific user."""
    try:
        async def _sync_user_emails():
            async with AsyncSessionLocal() as db:
                # Get user
                result = await db.execute(
                    select(User).where(User.user_id == UUID(user_id))
                )
                user = result.scalar_one_or_none()
                
                if not user or not user.is_active:
                    return {"status": "error", "message": "User not found or inactive"}
                
                # Get valid access token
                access_token = await auth_service.get_valid_access_token(user, db)
                
                if not access_token:
                    return {"status": "error", "message": "No valid access token"}
                
                # Fetch emails
                emails = await email_service.fetch_emails(user, access_token, db)
                
                # Queue emails for processing
                for email in emails:
                    process_email.delay(str(email.email_id))
                
                return {
                    "status": "success",
                    "emails_fetched": len(emails),
                    "user_id": user_id
                }
        
        return run_async(_sync_user_emails())
        
    except Exception as e:
        print(f"Error syncing emails for user {user_id}: {e}")
        # Retry with exponential backoff
        raise self.retry(countdown=60 * (2 ** self.request.retries), exc=e)


@celery_app.task(bind=True, max_retries=3)
def process_email(self, email_id: str):
    """Process a single email with AI extraction."""
    try:
        async def _process_email():
            async with AsyncSessionLocal() as db:
                # Get email
                result = await db.execute(
                    select(Email).where(Email.email_id == UUID(email_id))
                )
                email = result.scalar_one_or_none()
                
                if not email:
                    return {"status": "error", "message": "Email not found"}
                
                if email.is_processed:
                    return {"status": "skipped", "message": "Email already processed"}
                
                # Check if email is job-related
                is_job_related, confidence = email_service.is_job_related_email({
                    "subject": email.subject or "",
                    "body": email.body or "",
                    "sender": email.sender or "",
                })
                
                if not is_job_related:
                    # Mark as processed but don't extract data
                    email.is_processed = True
                    email.processing_confidence = confidence
                    await db.commit()
                    return {"status": "skipped", "message": "Not job-related"}
                
                # Extract application data using AI
                extracted_data, extraction_confidence = await ai_service.extract_application_data(
                    email.subject or "",
                    email.body or "",
                    email.sender or "",
                )
                
                # Store extracted data
                email.extracted_data = extracted_data
                email.processing_confidence = extraction_confidence
                email.is_processed = True
                
                # Try to link to existing application or create new one
                await _link_or_create_application(email, extracted_data, db)
                
                await db.commit()
                
                return {
                    "status": "success",
                    "email_id": email_id,
                    "confidence": extraction_confidence,
                    "extracted_data": extracted_data
                }
        
        return run_async(_process_email())
        
    except Exception as e:
        print(f"Error processing email {email_id}: {e}")
        raise self.retry(countdown=60 * (2 ** self.request.retries), exc=e)


async def _link_or_create_application(email: Email, extracted_data: dict, db: AsyncSession):
    """Link email to existing application or create new one."""
    try:
        company_name = extracted_data.get('company_name')
        job_title = extracted_data.get('job_title')
        
        if not company_name:
            return  # Can't link without company name
        
        # Try to find existing application
        query = select(Application).where(
            and_(
                Application.user_id == email.user_id,
                Application.company_name.ilike(f"%{company_name}%")
            )
        )
        
        if job_title:
            query = query.where(Application.job_title.ilike(f"%{job_title}%"))
        
        result = await db.execute(query)
        existing_app = result.scalar_one_or_none()
        
        if existing_app:
            # Link to existing application
            email.application_id = existing_app.application_id
            
            # Update application status if extracted
            status = extracted_data.get('status')
            if status and status != existing_app.current_status:
                existing_app.current_status = status
                
                # Create status update record
                from app.models import StatusUpdate
                status_update = StatusUpdate(
                    application_id=existing_app.application_id,
                    status=status,
                    notes=f"Status updated from email: {email.subject}",
                    created_by="system"
                )
                db.add(status_update)
        
        else:
            # Create new application if we have enough data
            if job_title:
                new_app = Application(
                    user_id=email.user_id,
                    company_name=company_name,
                    job_title=job_title,
                    application_date=email.received_at.date() if email.received_at else datetime.utcnow().date(),
                    current_status=extracted_data.get('status', 'applied'),
                    notes=f"Auto-created from email: {email.subject}",
                )
                
                # Add location if extracted
                location = extracted_data.get('location', {})
                if location:
                    new_app.location_city = location.get('city')
                    new_app.location_state = location.get('state')
                    new_app.location_country = location.get('country')
                    new_app.location_remote = location.get('remote', False)
                
                # Add salary if extracted
                salary = extracted_data.get('salary')
                if salary:
                    new_app.salary_range = salary
                
                # Add job description URL if found
                urls = extracted_data.get('urls', [])
                if urls:
                    new_app.job_description_link = urls[0]
                
                db.add(new_app)
                await db.flush()  # Get the ID
                
                email.application_id = new_app.application_id
                
                # Add contacts if extracted
                contacts = extracted_data.get('contacts', [])
                for contact_data in contacts:
                    from app.models import Contact
                    contact = Contact(
                        application_id=new_app.application_id,
                        name=contact_data.get('name'),
                        email=contact_data.get('email'),
                        role=contact_data.get('role', 'contact'),
                    )
                    db.add(contact)
                
                # Add key dates if extracted
                dates = extracted_data.get('dates', [])
                for date_data in dates:
                    from app.models import KeyDate
                    from datetime import datetime
                    
                    key_date = KeyDate(
                        application_id=new_app.application_id,
                        date_type=date_data.get('type', 'general'),
                        date_value=datetime.fromisoformat(date_data['date']).date(),
                        details=date_data.get('original_text'),
                    )
                    db.add(key_date)
        
    except Exception as e:
        print(f"Error linking/creating application: {e}")


@celery_app.task
def sync_all_users_emails():
    """Sync emails for all active users based on their frequency settings."""
    try:
        async def _sync_all_users():
            async with AsyncSessionLocal() as db:
                now = datetime.utcnow()
                
                # Get users who need email sync based on their frequency
                frequency_intervals = {
                    FetchFrequency.FIFTEEN_MIN: timedelta(minutes=15),
                    FetchFrequency.THIRTY_MIN: timedelta(minutes=30),
                    FetchFrequency.HOURLY: timedelta(hours=1),
                    FetchFrequency.DAILY: timedelta(days=1),
                }
                
                synced_users = 0
                
                for frequency, interval in frequency_intervals.items():
                    cutoff_time = now - interval
                    
                    result = await db.execute(
                        select(User).where(
                            and_(
                                User.is_active == True,
                                User.fetch_frequency == frequency,
                                or_(
                                    User.last_email_sync.is_(None),
                                    User.last_email_sync < cutoff_time
                                )
                            )
                        )
                    )
                    
                    users = result.scalars().all()
                    
                    for user in users:
                        # Queue email sync for each user
                        sync_user_emails.delay(str(user.user_id))
                        synced_users += 1
                
                return {"status": "success", "users_queued": synced_users}
        
        return run_async(_sync_all_users())
        
    except Exception as e:
        print(f"Error in sync_all_users_emails: {e}")
        return {"status": "error", "message": str(e)}


@celery_app.task
def process_unprocessed_emails():
    """Process all unprocessed emails."""
    try:
        async def _process_unprocessed():
            async with AsyncSessionLocal() as db:
                # Get unprocessed emails (limit to avoid overwhelming)
                result = await db.execute(
                    select(Email)
                    .where(Email.is_processed == False)
                    .limit(100)
                )
                
                emails = result.scalars().all()
                
                for email in emails:
                    process_email.delay(str(email.email_id))
                
                return {"status": "success", "emails_queued": len(emails)}
        
        return run_async(_process_unprocessed())
        
    except Exception as e:
        print(f"Error in process_unprocessed_emails: {e}")
        return {"status": "error", "message": str(e)}


@celery_app.task
def update_application_metrics():
    """Update daily application metrics for all users."""
    try:
        async def _update_metrics():
            async with AsyncSessionLocal() as db:
                from app.services.analytics_service import analytics_service
                
                # Get all active users
                result = await db.execute(
                    select(User).where(User.is_active == True)
                )
                users = result.scalars().all()
                
                updated_users = 0
                
                for user in users:
                    try:
                        await analytics_service.update_daily_metrics(user.user_id, db)
                        updated_users += 1
                    except Exception as e:
                        print(f"Error updating metrics for user {user.user_id}: {e}")
                        continue
                
                await db.commit()
                
                return {"status": "success", "users_updated": updated_users}
        
        return run_async(_update_metrics())
        
    except Exception as e:
        print(f"Error in update_application_metrics: {e}")
        return {"status": "error", "message": str(e)}


@celery_app.task
def cleanup_old_data():
    """Clean up old data according to retention policies."""
    try:
        async def _cleanup():
            async with AsyncSessionLocal() as db:
                from sqlalchemy import delete
                
                # Delete emails older than 90 days (configurable)
                ninety_days_ago = datetime.utcnow() - timedelta(days=90)
                
                # Delete old emails that are not linked to applications
                result = await db.execute(
                    delete(Email).where(
                        and_(
                            Email.created_at < ninety_days_ago,
                            Email.application_id.is_(None)
                        )
                    )
                )
                
                deleted_emails = result.rowcount
                
                # Delete old metrics (keep only last 2 years)
                two_years_ago = datetime.utcnow().date() - timedelta(days=730)
                
                from app.models import ApplicationMetric
                result = await db.execute(
                    delete(ApplicationMetric).where(
                        ApplicationMetric.date_recorded < two_years_ago
                    )
                )
                
                deleted_metrics = result.rowcount
                
                await db.commit()
                
                return {
                    "status": "success",
                    "deleted_emails": deleted_emails,
                    "deleted_metrics": deleted_metrics
                }
        
        return run_async(_cleanup())
        
    except Exception as e:
        print(f"Error in cleanup_old_data: {e}")
        return {"status": "error", "message": str(e)}
