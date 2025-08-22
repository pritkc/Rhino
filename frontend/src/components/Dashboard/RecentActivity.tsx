import React from 'react';
import { formatDistanceToNow } from 'date-fns';
import { 
  BriefcaseIcon,
  ArrowPathIcon,
  EnvelopeIcon,
} from '@heroicons/react/24/outline';
import { ActivityItem } from '../../types';
import clsx from 'clsx';

interface RecentActivityProps {
  activities: ActivityItem[];
}

const RecentActivity: React.FC<RecentActivityProps> = ({ activities }) => {
  if (activities.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <div className="mx-auto h-12 w-12 text-gray-400 mb-4">
          <BriefcaseIcon />
        </div>
        <p>No recent activity</p>
        <p className="text-sm mt-1">Your activity will appear here</p>
      </div>
    );
  }

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'new_application':
        return BriefcaseIcon;
      case 'status_update':
        return ArrowPathIcon;
      case 'email_received':
        return EnvelopeIcon;
      default:
        return BriefcaseIcon;
    }
  };

  const getActivityColor = (type: string) => {
    switch (type) {
      case 'new_application':
        return 'bg-blue-100 text-blue-600';
      case 'status_update':
        return 'bg-purple-100 text-purple-600';
      case 'email_received':
        return 'bg-green-100 text-green-600';
      default:
        return 'bg-gray-100 text-gray-600';
    }
  };

  const getStatusBadgeColor = (status?: string) => {
    if (!status) return 'badge-applied';
    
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

  return (
    <div className="flow-root">
      <ul className="-mb-8">
        {activities.map((activity, activityIdx) => {
          const Icon = getActivityIcon(activity.type);
          
          return (
            <li key={`${activity.type}-${activity.date}-${activityIdx}`}>
              <div className="relative pb-8">
                {activityIdx !== activities.length - 1 && (
                  <span
                    className="absolute left-4 top-4 -ml-px h-full w-0.5 bg-gray-200"
                    aria-hidden="true"
                  />
                )}
                <div className="relative flex space-x-3">
                  <div>
                    <span className={clsx(
                      'h-8 w-8 rounded-full flex items-center justify-center ring-8 ring-white',
                      getActivityColor(activity.type)
                    )}>
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                  </div>
                  <div className="flex min-w-0 flex-1 justify-between space-x-4 pt-1.5">
                    <div className="min-w-0 flex-1">
                      <p className="text-sm text-gray-900">
                        {activity.description}
                      </p>
                      {activity.company && activity.job_title && (
                        <div className="mt-1 flex items-center space-x-2">
                          <span className="text-xs text-gray-500">
                            {activity.company} • {activity.job_title}
                          </span>
                          {activity.status && (
                            <span className={clsx('badge text-xs', getStatusBadgeColor(activity.status))}>
                              {activity.status.replace('_', ' ')}
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                    <div className="whitespace-nowrap text-right text-sm text-gray-500">
                      {formatDistanceToNow(new Date(activity.date), { addSuffix: true })}
                    </div>
                  </div>
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
};

export default RecentActivity;



