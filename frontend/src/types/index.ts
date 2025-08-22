// Type definitions for the Rhino application

export interface User {
  user_id: string;
  email: string;
  full_name?: string;
  fetch_frequency: FetchFrequency;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_email_sync?: string;
}

export type FetchFrequency = '15min' | '30min' | 'hourly' | 'daily';

export type ApplicationStatus = 
  | 'applied'
  | 'under_review' 
  | 'interview_scheduled'
  | 'interview_completed'
  | 'offer_extended'
  | 'rejected'
  | 'withdrawn'
  | 'accepted';

export interface Application {
  application_id: string;
  user_id: string;
  company_name: string;
  job_title: string;
  application_date: string;
  current_status: ApplicationStatus;
  source_platform?: string;
  location_city?: string;
  location_state?: string;
  location_country?: string;
  location_remote: boolean;
  job_description_link?: string;
  salary_range?: string;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface ApplicationWithDetails extends Application {
  status_updates: StatusUpdate[];
  key_dates: KeyDate[];
  contacts: Contact[];
  email_count: number;
}

export interface StatusUpdate {
  update_id: string;
  application_id: string;
  status: ApplicationStatus;
  update_date: string;
  notes?: string;
  created_by: string;
}

export interface KeyDate {
  date_id: string;
  application_id: string;
  date_type: string;
  date_value: string;
  time_value?: string;
  details?: string;
  is_completed: boolean;
  created_at: string;
}

export interface Contact {
  contact_id: string;
  application_id: string;
  name?: string;
  email?: string;
  phone?: string;
  role?: string;
  company?: string;
  notes?: string;
  created_at: string;
}

export interface Email {
  email_id: string;
  user_id: string;
  application_id?: string;
  gmail_message_id: string;
  gmail_thread_id?: string;
  subject?: string;
  body?: string;
  sender?: string;
  recipient?: string;
  received_at?: string;
  email_type: EmailType;
  is_processed: boolean;
  processing_confidence?: number;
  extracted_data?: Record<string, any>;
  created_at: string;
}

export type EmailType = 
  | 'application_confirmation'
  | 'interview_invitation'
  | 'rejection'
  | 'offer'
  | 'general'
  | 'unknown';

export interface DashboardStats {
  total_applications: number;
  active_applications: number;
  interviews_scheduled: number;
  offers_received: number;
  rejection_rate: number;
  response_rate: number;
  avg_response_time_days?: number;
}

export interface ApplicationMetric {
  metric_id: string;
  user_id: string;
  date_recorded: string;
  total_applications: number;
  applications_this_week: number;
  interviews_scheduled: number;
  offers_received: number;
  rejections_received: number;
  response_rate?: number;
  created_at: string;
}

export interface DashboardData {
  stats: DashboardStats;
  applications: ApplicationWithDetails[];
  metrics: ApplicationMetric[];
  recent_activity: ActivityItem[];
}

export interface ActivityItem {
  type: 'status_update' | 'new_application' | 'email_received';
  date: string;
  description: string;
  company?: string;
  job_title?: string;
  status?: ApplicationStatus;
}

export interface DashboardFilters {
  status?: ApplicationStatus[];
  companies?: string[];
  date_from?: string;
  date_to?: string;
  location?: string;
  remote_only?: boolean;
  search?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface APIResponse<T = any> {
  success: boolean;
  message?: string;
  data?: T;
  errors?: string[];
}

export interface AuthToken {
  access_token: string;
  token_type: string;
  user: User;
}

export interface UserPreferences {
  preference_id: string;
  user_id: string;
  dashboard_layout: 'table' | 'kanban';
  default_filters?: DashboardFilters;
  notification_settings?: Record<string, any>;
  theme: 'light' | 'dark';
  timezone: string;
  created_at: string;
  updated_at: string;
}

// Form types
export interface ApplicationFormData {
  company_name: string;
  job_title: string;
  application_date: string;
  current_status: ApplicationStatus;
  source_platform?: string;
  location_city?: string;
  location_state?: string;
  location_country?: string;
  location_remote: boolean;
  job_description_link?: string;
  salary_range?: string;
  notes?: string;
}

export interface StatusUpdateFormData {
  status: ApplicationStatus;
  notes?: string;
}

export interface KeyDateFormData {
  date_type: string;
  date_value: string;
  time_value?: string;
  details?: string;
}

export interface ContactFormData {
  name?: string;
  email?: string;
  phone?: string;
  role?: string;
  company?: string;
  notes?: string;
}

// Chart data types
export interface ChartDataPoint {
  name: string;
  value: number;
  date?: string;
}

export interface TimelineDataPoint {
  date: string;
  applications: number;
  interviews: number;
  offers: number;
  rejections: number;
}

// UI State types
export interface LoadingState {
  isLoading: boolean;
  error?: string;
}

export interface ViewMode {
  mode: 'table' | 'kanban' | 'calendar';
}

export interface SortConfig {
  key: keyof Application;
  direction: 'asc' | 'desc';
}

// Export/Import types
export interface ExportRequest {
  format: 'csv' | 'json' | 'xlsx';
  filters?: DashboardFilters;
  fields?: string[];
}

// Notification types
export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
}



