"""Pydantic schemas for API request/response models."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, validator

from app.models import ApplicationStatus, EmailType, FetchFrequency


# Base schemas
class BaseSchema(BaseModel):
    """Base schema with common configuration."""
    
    class Config:
        from_attributes = True
        use_enum_values = True


# User schemas
class UserBase(BaseSchema):
    """Base user schema."""
    email: EmailStr
    full_name: Optional[str] = None
    fetch_frequency: FetchFrequency = FetchFrequency.HOURLY


class UserCreate(UserBase):
    """Schema for creating a user."""
    pass


class UserUpdate(BaseSchema):
    """Schema for updating a user."""
    full_name: Optional[str] = None
    fetch_frequency: Optional[FetchFrequency] = None


class User(UserBase):
    """Schema for user response."""
    user_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_email_sync: Optional[datetime] = None


class UserWithTokens(User):
    """Schema for user with token information (admin only)."""
    token_expires_at: Optional[datetime] = None


# Application schemas
class ApplicationBase(BaseSchema):
    """Base application schema."""
    company_name: str
    job_title: str
    application_date: date
    current_status: ApplicationStatus = ApplicationStatus.APPLIED
    source_platform: Optional[str] = None
    location_city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: Optional[str] = None
    location_remote: bool = False
    job_description_link: Optional[str] = None
    salary_range: Optional[str] = None
    notes: Optional[str] = None


class ApplicationCreate(ApplicationBase):
    """Schema for creating an application."""
    pass


class ApplicationUpdate(BaseSchema):
    """Schema for updating an application."""
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    application_date: Optional[date] = None
    current_status: Optional[ApplicationStatus] = None
    source_platform: Optional[str] = None
    location_city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: Optional[str] = None
    location_remote: Optional[bool] = None
    job_description_link: Optional[str] = None
    salary_range: Optional[str] = None
    notes: Optional[str] = None


class Application(ApplicationBase):
    """Schema for application response."""
    application_id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime


class ApplicationWithDetails(Application):
    """Schema for application with related data."""
    status_updates: List["StatusUpdate"] = []
    key_dates: List["KeyDate"] = []
    contacts: List["Contact"] = []
    email_count: int = 0


# Status update schemas
class StatusUpdateBase(BaseSchema):
    """Base status update schema."""
    status: ApplicationStatus
    notes: Optional[str] = None
    created_by: str = "user"


class StatusUpdateCreate(StatusUpdateBase):
    """Schema for creating a status update."""
    application_id: UUID


class StatusUpdate(StatusUpdateBase):
    """Schema for status update response."""
    update_id: UUID
    application_id: UUID
    update_date: datetime


# Key date schemas
class KeyDateBase(BaseSchema):
    """Base key date schema."""
    date_type: str
    date_value: date
    time_value: Optional[time] = None
    details: Optional[str] = None
    is_completed: bool = False


class KeyDateCreate(KeyDateBase):
    """Schema for creating a key date."""
    application_id: UUID


class KeyDateUpdate(BaseSchema):
    """Schema for updating a key date."""
    date_type: Optional[str] = None
    date_value: Optional[date] = None
    time_value: Optional[time] = None
    details: Optional[str] = None
    is_completed: Optional[bool] = None


class KeyDate(KeyDateBase):
    """Schema for key date response."""
    date_id: UUID
    application_id: UUID
    created_at: datetime


# Contact schemas
class ContactBase(BaseSchema):
    """Base contact schema."""
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    company: Optional[str] = None
    notes: Optional[str] = None


class ContactCreate(ContactBase):
    """Schema for creating a contact."""
    application_id: UUID


class ContactUpdate(ContactBase):
    """Schema for updating a contact."""
    pass


class Contact(ContactBase):
    """Schema for contact response."""
    contact_id: UUID
    application_id: UUID
    created_at: datetime


# Email schemas
class EmailBase(BaseSchema):
    """Base email schema."""
    gmail_message_id: str
    gmail_thread_id: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    sender: Optional[str] = None
    recipient: Optional[str] = None
    received_at: Optional[datetime] = None
    email_type: EmailType = EmailType.UNKNOWN


class Email(EmailBase):
    """Schema for email response."""
    email_id: UUID
    user_id: UUID
    application_id: Optional[UUID] = None
    is_processed: bool
    processing_confidence: Optional[Decimal] = None
    extracted_data: Optional[Dict[str, Any]] = None
    created_at: datetime


# User preference schemas
class UserPreferenceBase(BaseSchema):
    """Base user preference schema."""
    dashboard_layout: str = "table"
    default_filters: Optional[Dict[str, Any]] = None
    notification_settings: Optional[Dict[str, Any]] = None
    theme: str = "light"
    timezone: str = "UTC"


class UserPreferenceUpdate(UserPreferenceBase):
    """Schema for updating user preferences."""
    dashboard_layout: Optional[str] = None
    default_filters: Optional[Dict[str, Any]] = None
    notification_settings: Optional[Dict[str, Any]] = None
    theme: Optional[str] = None
    timezone: Optional[str] = None


class UserPreference(UserPreferenceBase):
    """Schema for user preference response."""
    preference_id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime


# Application metric schemas
class ApplicationMetricBase(BaseSchema):
    """Base application metric schema."""
    date_recorded: date
    total_applications: int = 0
    applications_this_week: int = 0
    interviews_scheduled: int = 0
    offers_received: int = 0
    rejections_received: int = 0
    response_rate: Optional[Decimal] = None


class ApplicationMetric(ApplicationMetricBase):
    """Schema for application metric response."""
    metric_id: UUID
    user_id: UUID
    created_at: datetime


# Dashboard schemas
class DashboardFilters(BaseSchema):
    """Schema for dashboard filters."""
    status: Optional[List[ApplicationStatus]] = None
    companies: Optional[List[str]] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    location: Optional[str] = None
    remote_only: Optional[bool] = None
    search: Optional[str] = None


class DashboardStats(BaseSchema):
    """Schema for dashboard statistics."""
    total_applications: int
    active_applications: int
    interviews_scheduled: int
    offers_received: int
    rejection_rate: float
    response_rate: float
    avg_response_time_days: Optional[float] = None


class DashboardData(BaseSchema):
    """Schema for dashboard data response."""
    stats: DashboardStats
    applications: List[ApplicationWithDetails]
    metrics: List[ApplicationMetric]
    recent_activity: List[Dict[str, Any]]


# Authentication schemas
class AuthURL(BaseSchema):
    """Schema for authentication URL response."""
    authorization_url: str
    state: str


class AuthCallback(BaseSchema):
    """Schema for authentication callback request."""
    code: str
    state: str


class AuthToken(BaseSchema):
    """Schema for authentication token response."""
    access_token: str
    token_type: str = "bearer"
    user: User


# API response schemas
class APIResponse(BaseSchema):
    """Generic API response schema."""
    success: bool
    message: Optional[str] = None
    data: Optional[Any] = None
    errors: Optional[List[str]] = None


class PaginatedResponse(BaseSchema):
    """Schema for paginated responses."""
    items: List[Any]
    total: int
    page: int
    per_page: int
    pages: int


# Search and filter schemas
class SearchRequest(BaseSchema):
    """Schema for search requests."""
    query: str
    filters: Optional[DashboardFilters] = None
    page: int = 1
    per_page: int = 20
    sort_by: Optional[str] = None
    sort_order: str = "desc"
    
    @validator("sort_order")
    def validate_sort_order(cls, v):
        if v not in ["asc", "desc"]:
            raise ValueError("sort_order must be 'asc' or 'desc'")
        return v


# Bulk operation schemas
class BulkStatusUpdate(BaseSchema):
    """Schema for bulk status updates."""
    application_ids: List[UUID]
    status: ApplicationStatus
    notes: Optional[str] = None


class BulkDeleteRequest(BaseSchema):
    """Schema for bulk delete requests."""
    application_ids: List[UUID]


# Export schemas
class ExportRequest(BaseSchema):
    """Schema for export requests."""
    format: str = "csv"  # csv, json, xlsx
    filters: Optional[DashboardFilters] = None
    fields: Optional[List[str]] = None
    
    @validator("format")
    def validate_format(cls, v):
        if v not in ["csv", "json", "xlsx"]:
            raise ValueError("format must be 'csv', 'json', or 'xlsx'")
        return v


# Update forward references
ApplicationWithDetails.model_rebuild()



