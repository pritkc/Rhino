import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { 
  ArrowLeftIcon,
  BuildingOfficeIcon,
  MapPinIcon,
  CalendarDaysIcon,
  LinkIcon,
} from '@heroicons/react/24/outline';
import { apiService } from '../services/api';
import LoadingSpinner from '../components/UI/LoadingSpinner';
import clsx from 'clsx';

const ApplicationDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  
  const { data: application, isLoading, error } = useQuery({
    queryKey: ['application', id],
    queryFn: () => apiService.getApplication(id!),
    enabled: !!id,
  });

  const getStatusBadgeColor = (status: string) => {
    switch (status) {
      case 'applied':
        return 'badge-applied';
      case 'under_review':
        return 'badge-under-review';
      case 'interview_scheduled':
        return 'badge-interview-scheduled';
      case 'interview_completed':
        return 'badge-interview-completed';
      case 'offer_extended':
        return 'badge-offer-extended';
      case 'rejected':
        return 'badge-rejected';
      case 'withdrawn':
        return 'badge-withdrawn';
      case 'accepted':
        return 'badge-accepted';
      default:
        return 'badge-applied';
    }
  };

  const formatStatus = (status: string) => {
    return status.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (error || !application) {
    return (
      <div className="text-center py-12">
        <div className="text-red-600 mb-4">
          <BuildingOfficeIcon className="mx-auto h-12 w-12" />
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">Application not found</h3>
        <p className="text-gray-600 mb-4">The application you're looking for doesn't exist.</p>
        <Link to="/applications" className="btn-primary">
          Back to Applications
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link
            to="/applications"
            className="p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100"
          >
            <ArrowLeftIcon className="h-5 w-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {application.job_title}
            </h1>
            <p className="text-lg text-gray-600">{application.company_name}</p>
          </div>
        </div>
        <div className="flex items-center space-x-3">
          <span className={clsx('badge', getStatusBadgeColor(application.current_status))}>
            {formatStatus(application.current_status)}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Application Details */}
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Application Details</h3>
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-sm font-medium text-gray-500">Application Date</dt>
                <dd className="mt-1 text-sm text-gray-900 flex items-center">
                  <CalendarDaysIcon className="h-4 w-4 mr-2 text-gray-400" />
                  {formatDate(application.application_date)}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Location</dt>
                <dd className="mt-1 text-sm text-gray-900 flex items-center">
                  <MapPinIcon className="h-4 w-4 mr-2 text-gray-400" />
                  {application.location_remote ? (
                    <span className="text-green-600">Remote</span>
                  ) : application.location_city ? (
                    <span>
                      {application.location_city}
                      {application.location_state && `, ${application.location_state}`}
                      {application.location_country && `, ${application.location_country}`}
                    </span>
                  ) : (
                    <span className="text-gray-400">Not specified</span>
                  )}
                </dd>
              </div>
              {application.source_platform && (
                <div>
                  <dt className="text-sm font-medium text-gray-500">Source</dt>
                  <dd className="mt-1 text-sm text-gray-900">{application.source_platform}</dd>
                </div>
              )}
              {application.salary_range && (
                <div>
                  <dt className="text-sm font-medium text-gray-500">Salary Range</dt>
                  <dd className="mt-1 text-sm text-gray-900">{application.salary_range}</dd>
                </div>
              )}
              {application.job_description_link && (
                <div className="sm:col-span-2">
                  <dt className="text-sm font-medium text-gray-500">Job Description</dt>
                  <dd className="mt-1 text-sm text-gray-900">
                    <a
                      href={application.job_description_link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center text-primary-600 hover:text-primary-700"
                    >
                      <LinkIcon className="h-4 w-4 mr-2" />
                      View Job Description
                    </a>
                  </dd>
                </div>
              )}
            </dl>
            {application.notes && (
              <div className="mt-6">
                <dt className="text-sm font-medium text-gray-500 mb-2">Notes</dt>
                <dd className="text-sm text-gray-900 whitespace-pre-wrap">
                  {application.notes}
                </dd>
              </div>
            )}
          </div>

          {/* Status History */}
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Status History</h3>
            {application.status_updates && application.status_updates.length > 0 ? (
              <div className="flow-root">
                <ul className="-mb-8">
                  {application.status_updates.map((update, updateIdx) => (
                    <li key={update.update_id}>
                      <div className="relative pb-8">
                        {updateIdx !== application.status_updates.length - 1 && (
                          <span
                            className="absolute left-4 top-4 -ml-px h-full w-0.5 bg-gray-200"
                            aria-hidden="true"
                          />
                        )}
                        <div className="relative flex space-x-3">
                          <div>
                            <span className={clsx(
                              'h-8 w-8 rounded-full flex items-center justify-center ring-8 ring-white text-xs font-medium',
                              getStatusBadgeColor(update.status).replace('badge-', 'bg-').replace('text-', 'text-white bg-') + ' bg-opacity-80'
                            )}>
                              {update.status.charAt(0).toUpperCase()}
                            </span>
                          </div>
                          <div className="flex min-w-0 flex-1 justify-between space-x-4 pt-1.5">
                            <div>
                              <p className="text-sm text-gray-900">
                                Status changed to <strong>{formatStatus(update.status)}</strong>
                              </p>
                              {update.notes && (
                                <p className="mt-1 text-sm text-gray-500">{update.notes}</p>
                              )}
                            </div>
                            <div className="whitespace-nowrap text-right text-sm text-gray-500">
                              {new Date(update.update_date).toLocaleDateString()}
                            </div>
                          </div>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="text-gray-500 text-sm">No status updates yet.</p>
            )}
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Quick Actions */}
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Quick Actions</h3>
            <div className="space-y-3">
              <button className="btn-primary w-full">
                Update Status
              </button>
              <button className="btn-secondary w-full">
                Add Note
              </button>
              <button className="btn-secondary w-full">
                Schedule Follow-up
              </button>
            </div>
          </div>

          {/* Key Dates */}
          {application.key_dates && application.key_dates.length > 0 && (
            <div className="card p-6">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Key Dates</h3>
              <div className="space-y-3">
                {application.key_dates.map((keyDate) => (
                  <div key={keyDate.date_id} className="flex justify-between items-center">
                    <div>
                      <p className="text-sm font-medium text-gray-900">
                        {keyDate.date_type.replace('_', ' ')}
                      </p>
                      {keyDate.details && (
                        <p className="text-xs text-gray-500">{keyDate.details}</p>
                      )}
                    </div>
                    <div className="text-sm text-gray-500">
                      {new Date(keyDate.date_value).toLocaleDateString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Contacts */}
          {application.contacts && application.contacts.length > 0 && (
            <div className="card p-6">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Contacts</h3>
              <div className="space-y-3">
                {application.contacts.map((contact) => (
                  <div key={contact.contact_id} className="border-b border-gray-200 pb-3 last:border-b-0 last:pb-0">
                    <p className="text-sm font-medium text-gray-900">
                      {contact.name || 'Unknown'}
                    </p>
                    {contact.role && (
                      <p className="text-xs text-gray-500">{contact.role}</p>
                    )}
                    {contact.email && (
                      <a
                        href={`mailto:${contact.email}`}
                        className="text-xs text-primary-600 hover:text-primary-700"
                      >
                        {contact.email}
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Related Emails */}
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Related Emails</h3>
            <p className="text-sm text-gray-500">
              {application.email_count || 0} email(s) related to this application
            </p>
            {application.email_count > 0 && (
              <Link
                to={`/emails?application_id=${application.application_id}`}
                className="mt-2 text-sm text-primary-600 hover:text-primary-700"
              >
                View emails →
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ApplicationDetail;



