import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import { useAuth } from '../hooks/useAuth';
import { apiService } from '../services/api';
import LoadingSpinner from '../components/UI/LoadingSpinner';

const Settings: React.FC = () => {
  const { user, revokeAccess } = useAuth();
  const queryClient = useQueryClient();

  // Fetch user preferences
  const { data: preferences, isLoading: isLoadingPreferences } = useQuery({
    queryKey: ['user', 'preferences'],
    queryFn: () => apiService.getUserPreferences(),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm({
    defaultValues: {
      full_name: user?.full_name || '',
      fetch_frequency: user?.fetch_frequency || 'hourly',
      dashboard_layout: preferences?.dashboard_layout || 'table',
      theme: preferences?.theme || 'light',
      timezone: preferences?.timezone || 'UTC',
    },
  });

  // Update profile mutation
  const updateProfileMutation = useMutation({
    mutationFn: (data: any) => apiService.updateUserProfile(data),
    onSuccess: () => {
      toast.success('Profile updated successfully');
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to update profile');
    },
  });

  // Update preferences mutation
  const updatePreferencesMutation = useMutation({
    mutationFn: (data: any) => apiService.updateUserPreferences(data),
    onSuccess: () => {
      toast.success('Preferences updated successfully');
      queryClient.invalidateQueries({ queryKey: ['user', 'preferences'] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to update preferences');
    },
  });

  const onSubmit = (data: any) => {
    // Split data into profile and preferences
    const profileData = {
      full_name: data.full_name,
      fetch_frequency: data.fetch_frequency,
    };

    const preferencesData = {
      dashboard_layout: data.dashboard_layout,
      theme: data.theme,
      timezone: data.timezone,
    };

    // Update both profile and preferences
    Promise.all([
      updateProfileMutation.mutateAsync(profileData),
      updatePreferencesMutation.mutateAsync(preferencesData),
    ]).then(() => {
      reset(data); // Reset form with new values
    });
  };

  const handleRevokeAccess = async () => {
    if (window.confirm('Are you sure you want to revoke Gmail access? This will delete all your data and cannot be undone.')) {
      try {
        await revokeAccess();
      } catch (error) {
        // Error handling is done in the auth hook
      }
    }
  };

  // Reset form when preferences load
  React.useEffect(() => {
    if (preferences && user) {
      reset({
        full_name: user.full_name || '',
        fetch_frequency: user.fetch_frequency || 'hourly',
        dashboard_layout: preferences.dashboard_layout || 'table',
        theme: preferences.theme || 'light',
        timezone: preferences.timezone || 'UTC',
      });
    }
  }, [preferences, user, reset]);

  if (isLoadingPreferences) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold leading-7 text-gray-900 sm:truncate sm:text-3xl sm:tracking-tight">
          Settings
        </h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage your account settings and preferences
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Profile Settings */}
        <div className="card p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Profile</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label htmlFor="email" className="label">
                Email Address
              </label>
              <input
                type="email"
                id="email"
                className="input bg-gray-50"
                value={user?.email || ''}
                disabled
              />
              <p className="mt-1 text-sm text-gray-500">
                Your email address cannot be changed.
              </p>
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="full_name" className="label">
                Full Name
              </label>
              <input
                type="text"
                id="full_name"
                className="input"
                {...register('full_name')}
              />
            </div>

            <div>
              <label htmlFor="fetch_frequency" className="label">
                Email Sync Frequency
              </label>
              <select
                id="fetch_frequency"
                className="select"
                {...register('fetch_frequency')}
              >
                <option value="15min">Every 15 minutes</option>
                <option value="30min">Every 30 minutes</option>
                <option value="hourly">Every hour</option>
                <option value="daily">Daily</option>
              </select>
              <p className="mt-1 text-sm text-gray-500">
                How often we should check for new emails.
              </p>
            </div>
          </div>
        </div>

        {/* Dashboard Preferences */}
        <div className="card p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Dashboard Preferences</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="dashboard_layout" className="label">
                Default Layout
              </label>
              <select
                id="dashboard_layout"
                className="select"
                {...register('dashboard_layout')}
              >
                <option value="table">Table View</option>
                <option value="kanban">Kanban Board</option>
              </select>
            </div>

            <div>
              <label htmlFor="theme" className="label">
                Theme
              </label>
              <select
                id="theme"
                className="select"
                {...register('theme')}
              >
                <option value="light">Light</option>
                <option value="dark">Dark (Coming Soon)</option>
              </select>
            </div>

            <div>
              <label htmlFor="timezone" className="label">
                Timezone
              </label>
              <select
                id="timezone"
                className="select"
                {...register('timezone')}
              >
                <option value="UTC">UTC</option>
                <option value="America/New_York">Eastern Time</option>
                <option value="America/Chicago">Central Time</option>
                <option value="America/Denver">Mountain Time</option>
                <option value="America/Los_Angeles">Pacific Time</option>
              </select>
            </div>
          </div>
        </div>

        {/* Save Button */}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={!isDirty || updateProfileMutation.isPending || updatePreferencesMutation.isPending}
            className="btn-primary"
          >
            {(updateProfileMutation.isPending || updatePreferencesMutation.isPending) ? (
              <>
                <LoadingSpinner size="sm" className="mr-2" />
                Saving...
              </>
            ) : (
              'Save Changes'
            )}
          </button>
        </div>
      </form>

      {/* Danger Zone */}
      <div className="card p-6 border-red-200">
        <h3 className="text-lg font-medium text-red-900 mb-4">Danger Zone</h3>
        <div className="bg-red-50 p-4 rounded-md">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <h4 className="text-sm font-medium text-red-800">Revoke Gmail Access</h4>
              <div className="mt-2 text-sm text-red-700">
                <p>
                  This will permanently delete all your applications, emails, and data. 
                  This action cannot be undone.
                </p>
              </div>
              <div className="mt-4">
                <button
                  type="button"
                  onClick={handleRevokeAccess}
                  className="btn-error"
                >
                  Revoke Access & Delete Data
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Settings;



