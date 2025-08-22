"""SQLAlchemy models for the job application tracking system."""

import enum
from datetime import date, datetime, time
from decimal import Decimal
from typing import List, Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    LargeBinary,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class ApplicationStatus(str, enum.Enum):
    """Enum for application statuses."""
    APPLIED = "applied"
    UNDER_REVIEW = "under_review"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    OFFER_EXTENDED = "offer_extended"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    ACCEPTED = "accepted"


class FetchFrequency(str, enum.Enum):
    """Enum for email fetch frequencies."""
    FIFTEEN_MIN = "15min"
    THIRTY_MIN = "30min"
    HOURLY = "hourly"
    DAILY = "daily"


class EmailType(str, enum.Enum):
    """Enum for email types."""
    APPLICATION_CONFIRMATION = "application_confirmation"
    INTERVIEW_INVITATION = "interview_invitation"
    REJECTION = "rejection"
    OFFER = "offer"
    GENERAL = "general"
    UNKNOWN = "unknown"


class User(Base):
    """User model for storing user information and OAuth tokens."""
    
    __tablename__ = "users"
    
    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255))
    oauth_token = Column(Text)  # Encrypted access token
    refresh_token = Column(Text)  # Encrypted refresh token
    token_expires_at = Column(DateTime(timezone=True))
    fetch_frequency = Column(Enum(FetchFrequency), default=FetchFrequency.HOURLY)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_email_sync = Column(DateTime(timezone=True))
    
    # Relationships
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    emails = relationship("Email", back_populates="user", cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    metrics = relationship("ApplicationMetric", back_populates="user", cascade="all, delete-orphan")


class Application(Base):
    """Application model for storing job application information."""
    
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint('user_id', 'company_name', 'job_title', 'application_date'),
    )
    
    application_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    company_name = Column(String(255), nullable=False, index=True)
    job_title = Column(String(500), nullable=False)
    application_date = Column(Date, nullable=False, index=True)
    current_status = Column(Enum(ApplicationStatus), default=ApplicationStatus.APPLIED, index=True)
    source_platform = Column(String(100))
    location_city = Column(String(100))
    location_state = Column(String(100))
    location_country = Column(String(100))
    location_remote = Column(Boolean, default=False)
    job_description_link = Column(Text)
    salary_range = Column(String(100))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="applications")
    status_updates = relationship("StatusUpdate", back_populates="application", cascade="all, delete-orphan")
    key_dates = relationship("KeyDate", back_populates="application", cascade="all, delete-orphan")
    contacts = relationship("Contact", back_populates="application", cascade="all, delete-orphan")
    emails = relationship("Email", back_populates="application")


class StatusUpdate(Base):
    """Status update model for tracking application status history."""
    
    __tablename__ = "status_updates"
    
    update_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(Enum(ApplicationStatus), nullable=False)
    update_date = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    notes = Column(Text)
    created_by = Column(String(50), default="system")  # 'system' or 'user'
    
    # Relationships
    application = relationship("Application", back_populates="status_updates")


class KeyDate(Base):
    """Key date model for storing important dates related to applications."""
    
    __tablename__ = "key_dates"
    
    date_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False, index=True)
    date_type = Column(String(50), nullable=False)  # 'interview', 'deadline', 'follow_up', etc.
    date_value = Column(Date, nullable=False, index=True)
    time_value = Column(Time)
    details = Column(Text)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    application = relationship("Application", back_populates="key_dates")


class Contact(Base):
    """Contact model for storing contact information related to applications."""
    
    __tablename__ = "contacts"
    
    contact_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255))
    email = Column(String(255), index=True)
    phone = Column(String(50))
    role = Column(String(100))  # 'recruiter', 'hiring_manager', 'hr', etc.
    company = Column(String(255))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    application = relationship("Application", back_populates="contacts")


class Email(Base):
    """Email model for storing raw emails and processing metadata."""
    
    __tablename__ = "emails"
    
    email_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.application_id", ondelete="SET NULL"), index=True)
    gmail_message_id = Column(String(255), unique=True, nullable=False, index=True)
    gmail_thread_id = Column(String(255), index=True)
    subject = Column(Text)
    body = Column(Text)
    sender = Column(String(255))
    recipient = Column(String(255))
    received_at = Column(DateTime(timezone=True), index=True)
    email_type = Column(Enum(EmailType), default=EmailType.UNKNOWN)
    is_processed = Column(Boolean, default=False, index=True)
    processing_confidence = Column(Numeric(3, 2))  # 0.00 to 1.00
    raw_headers = Column(JSONB)
    extracted_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="emails")
    application = relationship("Application", back_populates="emails")
    attachments = relationship("EmailAttachment", back_populates="email", cascade="all, delete-orphan")


class EmailAttachment(Base):
    """Email attachment model for storing email attachments."""
    
    __tablename__ = "email_attachments"
    
    attachment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email_id = Column(UUID(as_uuid=True), ForeignKey("emails.email_id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255))
    content_type = Column(String(100))
    size_bytes = Column(Integer)
    attachment_data = Column(LargeBinary)  # Store small attachments directly
    storage_path = Column(Text)  # Path for larger files stored externally
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    email = relationship("Email", back_populates="attachments")


class UserPreference(Base):
    """User preference model for storing user dashboard preferences."""
    
    __tablename__ = "user_preferences"
    
    preference_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    dashboard_layout = Column(String(20), default="table")  # 'table' or 'kanban'
    default_filters = Column(JSONB)
    notification_settings = Column(JSONB)
    theme = Column(String(20), default="light")
    timezone = Column(String(50), default="UTC")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="preferences")


class ApplicationMetric(Base):
    """Application metric model for storing daily analytics data."""
    
    __tablename__ = "application_metrics"
    __table_args__ = (
        UniqueConstraint('user_id', 'date_recorded'),
    )
    
    metric_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    date_recorded = Column(Date, nullable=False, index=True)
    total_applications = Column(Integer, default=0)
    applications_this_week = Column(Integer, default=0)
    interviews_scheduled = Column(Integer, default=0)
    offers_received = Column(Integer, default=0)
    rejections_received = Column(Integer, default=0)
    response_rate = Column(Numeric(5, 2))  # Percentage
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="metrics")



