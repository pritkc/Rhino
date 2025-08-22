import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { 
  BriefcaseIcon,
  CalendarDaysIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon,
  ArrowTrendingUpIcon,
} from '@heroicons/react/24/outline';
import { apiService } from '../services/api';
import LoadingSpinner from '../components/UI/LoadingSpinner';
import StatsCard, { ColorType, ChangeType } from '../components/Dashboard/StatsCard';
import ApplicationsChart from '../components/Dashboard/ApplicationsChart';
import StatusBreakdownChart from '../components/Dashboard/StatusBreakdownChart';
import RecentActivity from '../components/Dashboard/RecentActivity';
import QuickActions from '../components/Dashboard/QuickActions';

interface StatCardData {
  title: string;
  value: string | number;
  icon: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  color: ColorType;
  change: string;
  changeType: ChangeType;
}

const Dashboard: React.FC = () => {
  // Fetch dashboard data
  const { data: dashboardData, isLoading: isDashboardLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => apiService.getDashboardData(),
  });

  // Fetch metrics for charts
  const { data: metricsData, isLoading: isMetricsLoading } = useQuery({
    queryKey: ['dashboard', 'metrics'],
    queryFn: () => apiService.getMetrics(30),
  });

  // Fetch status breakdown
  const { data: statusBreakdown, isLoading: isStatusLoading } = useQuery({
    queryKey: ['dashboard', 'status-breakdown'],
    queryFn: () => apiService.getStatusBreakdown(),
  });

  if (isDashboardLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  const stats = dashboardData?.stats;
  
  const statsCards: StatCardData[] = [
    {
      title: 'Total Applications',
      value: stats?.total_applications || 0,
      icon: BriefcaseIcon,
      color: 'blue',
      change: '+12%',
      changeType: 'positive',
    },
    {
      title: 'Active Applications',
      value: stats?.active_applications || 0,
      icon: ClockIcon,
      color: 'yellow',
      change: '+5%',
      changeType: 'positive',
    },
    {
      title: 'Interviews Scheduled',
      value: stats?.interviews_scheduled || 0,
      icon: CalendarDaysIcon,
      color: 'purple',
      change: '+8%',
      changeType: 'positive',
    },
    {
      title: 'Offers Received',
      value: stats?.offers_received || 0,
      icon: CheckCircleIcon,
      color: 'green',
      change: '+2',
      changeType: 'positive',
    },
    {
      title: 'Response Rate',
      value: `${stats?.response_rate?.toFixed(1) || 0}%`,
      icon: ArrowTrendingUpIcon,
      color: 'indigo',
      change: '+3.2%',
      changeType: 'positive',
    },
    {
      title: 'Rejection Rate',
      value: `${stats?.rejection_rate?.toFixed(1) || 0}%`,
      icon: XCircleIcon,
      color: 'red',
      change: '-2.1%',
      changeType: 'negative',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold leading-7 text-gray-900 sm:truncate sm:text-3xl sm:tracking-tight">
            Dashboard
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Track your job application progress and performance
          </p>
        </div>
        <div className="mt-4 flex md:ml-4 md:mt-0">
          <QuickActions />
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {statsCards.map((stat) => (
          <StatsCard
            key={stat.title}
            title={stat.title}
            value={stat.value}
            icon={stat.icon}
            color={stat.color}
            change={stat.change}
            changeType={stat.changeType}
          />
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Applications Timeline Chart */}
        <div className="card p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            Application Timeline (Last 30 Days)
          </h3>
          {isMetricsLoading ? (
            <div className="flex items-center justify-center h-64">
              <LoadingSpinner />
            </div>
          ) : (
            <ApplicationsChart data={metricsData?.metrics || []} />
          )}
        </div>

        {/* Status Breakdown Chart */}
        <div className="card p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            Application Status Breakdown
          </h3>
          {isStatusLoading ? (
            <div className="flex items-center justify-center h-64">
              <LoadingSpinner />
            </div>
          ) : (
            <StatusBreakdownChart data={statusBreakdown?.status_breakdown || []} />
          )}
        </div>
      </div>

      {/* Recent Activity and Quick Stats */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Recent Activity */}
        <div className="lg:col-span-2">
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Recent Activity
            </h3>
            <RecentActivity activities={dashboardData?.recent_activity || []} />
          </div>
        </div>

        {/* Quick Stats */}
        <div className="space-y-6">
          {/* Average Response Time */}
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Average Response Time
            </h3>
            <div className="text-2xl font-bold text-gray-900">
              {stats?.avg_response_time_days 
                ? `${Math.round(stats.avg_response_time_days)} days`
                : 'N/A'
              }
            </div>
            <p className="text-sm text-gray-500 mt-1">
              Time to first response
            </p>
          </div>

          {/* This Week's Progress */}
          <div className="card p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              This Week's Progress
            </h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Applications Sent</span>
                <span className="text-sm font-medium">
                  {dashboardData?.metrics?.[0]?.applications_this_week || 0}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Interviews</span>
                <span className="text-sm font-medium">
                  {stats?.interviews_scheduled || 0}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Offers</span>
                <span className="text-sm font-medium">
                  {stats?.offers_received || 0}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;