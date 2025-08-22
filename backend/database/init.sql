-- Create database user
CREATE USER rhino_user WITH PASSWORD 'rhino_password';

-- Create database extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create enum types
CREATE TYPE application_status AS ENUM (
    'applied',
    'under_review',
    'interview_scheduled',
    'interview_completed',
    'offer_extended',
    'rejected',
    'withdrawn',
    'accepted'
);

CREATE TYPE fetch_frequency AS ENUM (
    '15min',
    '30min',
    'hourly',
    'daily'
);

CREATE TYPE email_type AS ENUM (
    'application_confirmation',
    'interview_invitation',
    'rejection',
    'offer',
    'general',
    'unknown'
);

-- Create tables

-- Users table
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255),
    oauth_token TEXT, -- Encrypted
    refresh_token TEXT, -- Encrypted
    token_expires_at TIMESTAMP WITH TIME ZONE,
    fetch_frequency fetch_frequency DEFAULT 'hourly',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_email_sync TIMESTAMP WITH TIME ZONE
);

-- Rest of the tables and schema remain the same...

-- Grant permissions to rhino_user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO rhino_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO rhino_user;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO rhino_user;