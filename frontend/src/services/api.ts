// API service for communicating with the backend

import axios, { AxiosInstance } from 'axios';
import { 
  APIResponse, 
  Application, 
  ApplicationFormData, 
  ApplicationWithDetails,
  AuthToken,
  DashboardData,
  DashboardStats,
  Email,
  PaginatedResponse,
  User,
  UserPreferences,
  StatusUpdateFormData,
  KeyDateFormData,
  ContactFormData,
  ExportRequest,
} from '../types';

class ApiService {
  private api: AxiosInstance;
  private baseURL: string;

  constructor() {
    this.baseURL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
    
    this.api = axios.create({
      baseURL: this.baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.api.interceptors.request.use(
      (config) => {
        const token = this.getToken();
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor for error handling
    this.api.interceptors.response.use(
      (response) => response,
      async (error) => {
        if (error.response?.status === 401) {
          this.clearToken();
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // Token management
  private getToken(): string | null {
    return localStorage.getItem('rhino_token');
  }

  private setToken(token: string): void {
    localStorage.setItem('rhino_token', token);
  }

  private clearToken(): void {
    localStorage.removeItem('rhino_token');
  }

  // Authentication endpoints
  async getAuthUrl(): Promise<{ authorization_url: string; state: string }> {
    const response = await this.api.get('/auth/login');
    return response.data;
  }

  async handleAuthCallback(code: string, state: string): Promise<AuthToken> {
    const response = await this.api.get('/auth/callback', {
      params: { code, state }
    });
    const authData = response.data;
    this.setToken(authData.access_token);
    return authData;
  }

  async refreshToken(): Promise<AuthToken> {
    const response = await this.api.post('/auth/refresh');
    const authData = response.data;
    this.setToken(authData.access_token);
    return authData;
  }

  async logout(): Promise<void> {
    try {
      await this.api.post('/auth/logout');
    } finally {
      this.clearToken();
    }
  }

  async getCurrentUser(): Promise<AuthToken> {
    const response = await this.api.get('/auth/me');
    return response.data;
  }

  async revokeAccess(): Promise<APIResponse> {
    const response = await this.api.delete('/auth/revoke');
    this.clearToken();
    return response.data;
  }

  // User endpoints
  async getUserProfile(): Promise<User> {
    const response = await this.api.get('/users/profile');
    return response.data;
  }

  async updateUserProfile(data: Partial<User>): Promise<APIResponse<User>> {
    const response = await this.api.put('/users/profile', data);
    return response.data;
  }

  async getUserPreferences(): Promise<UserPreferences> {
    const response = await this.api.get('/users/preferences');
    return response.data;
  }

  async updateUserPreferences(data: Partial<UserPreferences>): Promise<APIResponse> {
    const response = await this.api.put('/users/preferences', data);
    return response.data;
  }

  async deleteAccount(): Promise<APIResponse> {
    const response = await this.api.delete('/users/account');
    return response.data;
  }

  async getUserStats(): Promise<any> {
    const response = await this.api.get('/users/stats');
    return response.data;
  }

  // Application endpoints
  async getApplications(params?: {
    page?: number;
    per_page?: number;
    status?: string;
    company?: string;
    search?: string;
    sort_by?: string;
    sort_order?: string;
  }): Promise<PaginatedResponse<Application>> {
    const response = await this.api.get('/applications/', { params });
    return response.data;
  }

  async createApplication(data: ApplicationFormData): Promise<Application> {
    const response = await this.api.post('/applications/', data);
    return response.data;
  }

  async getApplication(id: string): Promise<ApplicationWithDetails> {
    const response = await this.api.get(`/applications/${id}`);
    return response.data;
  }

  async updateApplication(id: string, data: Partial<ApplicationFormData>): Promise<Application> {
    const response = await this.api.put(`/applications/${id}`, data);
    return response.data;
  }

  async deleteApplication(id: string): Promise<APIResponse> {
    const response = await this.api.delete(`/applications/${id}`);
    return response.data;
  }

  async addStatusUpdate(applicationId: string, data: StatusUpdateFormData): Promise<APIResponse> {
    const response = await this.api.post(`/applications/${applicationId}/status`, data);
    return response.data;
  }

  async addKeyDate(applicationId: string, data: KeyDateFormData): Promise<APIResponse> {
    const response = await this.api.post(`/applications/${applicationId}/dates`, data);
    return response.data;
  }

  async addContact(applicationId: string, data: ContactFormData): Promise<APIResponse> {
    const response = await this.api.post(`/applications/${applicationId}/contacts`, data);
    return response.data;
  }

  async bulkUpdateStatus(applicationIds: string[], status: string, notes?: string): Promise<APIResponse> {
    const response = await this.api.post('/applications/bulk/status', {
      application_ids: applicationIds,
      status,
      notes,
    });
    return response.data;
  }

  async bulkDeleteApplications(applicationIds: string[]): Promise<APIResponse> {
    const response = await this.api.delete('/applications/bulk', {
      data: { application_ids: applicationIds }
    });
    return response.data;
  }

  // Email endpoints
  async getEmails(params?: {
    page?: number;
    per_page?: number;
    application_id?: string;
    email_type?: string;
    processed_only?: boolean;
  }): Promise<PaginatedResponse<Email>> {
    const response = await this.api.get('/emails/', { params });
    return response.data;
  }

  async getEmail(id: string): Promise<Email> {
    const response = await this.api.get(`/emails/${id}`);
    return response.data;
  }

  async syncEmails(): Promise<APIResponse> {
    const response = await this.api.post('/emails/sync');
    return response.data;
  }

  async reprocessEmail(id: string): Promise<APIResponse> {
    const response = await this.api.post(`/emails/${id}/reprocess`);
    return response.data;
  }

  async getUnprocessedEmailCount(): Promise<{ unprocessed_count: number }> {
    const response = await this.api.get('/emails/unprocessed/count');
    return response.data;
  }

  async deleteEmail(id: string): Promise<APIResponse> {
    const response = await this.api.delete(`/emails/${id}`);
    return response.data;
  }

  // Dashboard endpoints
  async getDashboardData(): Promise<DashboardData> {
    const response = await this.api.get('/dashboard/');
    return response.data;
  }

  async getDashboardStats(): Promise<DashboardStats> {
    const response = await this.api.get('/dashboard/stats');
    return response.data;
  }

  async getMetrics(days: number = 30): Promise<any> {
    const response = await this.api.get('/dashboard/metrics', { params: { days } });
    return response.data;
  }

  async getStatusBreakdown(): Promise<any> {
    const response = await this.api.get('/dashboard/analytics/status-breakdown');
    return response.data;
  }

  async getTopCompanies(limit: number = 10): Promise<any> {
    const response = await this.api.get('/dashboard/analytics/companies', { params: { limit } });
    return response.data;
  }

  async getApplicationTimeline(months: number = 6): Promise<any> {
    const response = await this.api.get('/dashboard/analytics/timeline', { params: { months } });
    return response.data;
  }

  async getRecentActivity(limit: number = 20): Promise<any> {
    const response = await this.api.get('/dashboard/recent-activity', { params: { limit } });
    return response.data;
  }

  async exportData(request: ExportRequest): Promise<APIResponse> {
    const response = await this.api.post('/dashboard/export', request);
    return response.data;
  }

  // Utility methods
  isAuthenticated(): boolean {
    return !!this.getToken();
  }

  async healthCheck(): Promise<any> {
    const response = await this.api.get('/health');
    return response.data;
  }
}

// Create and export singleton instance
export const apiService = new ApiService();
export default apiService;