import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { ApplicationMetric } from '../../types';

interface ApplicationsChartProps {
  data: ApplicationMetric[];
}

const ApplicationsChart: React.FC<ApplicationsChartProps> = ({ data }) => {
  // Transform data for chart
  const chartData = data.map(metric => ({
    date: new Date(metric.date_recorded).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
    }),
    applications: metric.applications_this_week,
    interviews: metric.interviews_scheduled,
    offers: metric.offers_received,
    rejections: metric.rejections_received,
  }));

  if (chartData.length === 0) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-500">
        <div className="text-center">
          <p>No data available</p>
          <p className="text-sm mt-1">Start applying to jobs to see your progress</p>
        </div>
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart
        data={chartData}
        margin={{
          top: 5,
          right: 30,
          left: 20,
          bottom: 5,
        }}
      >
        <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
        <XAxis 
          dataKey="date" 
          tick={{ fontSize: 12 }}
          tickLine={{ stroke: '#6b7280' }}
        />
        <YAxis 
          tick={{ fontSize: 12 }}
          tickLine={{ stroke: '#6b7280' }}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: '#fff',
            border: '1px solid #e5e7eb',
            borderRadius: '8px',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          }}
        />
        <Legend />
        <Line
          type="monotone"
          dataKey="applications"
          stroke="#3b82f6"
          strokeWidth={2}
          dot={{ fill: '#3b82f6', strokeWidth: 2, r: 4 }}
          name="Applications"
        />
        <Line
          type="monotone"
          dataKey="interviews"
          stroke="#8b5cf6"
          strokeWidth={2}
          dot={{ fill: '#8b5cf6', strokeWidth: 2, r: 4 }}
          name="Interviews"
        />
        <Line
          type="monotone"
          dataKey="offers"
          stroke="#10b981"
          strokeWidth={2}
          dot={{ fill: '#10b981', strokeWidth: 2, r: 4 }}
          name="Offers"
        />
        <Line
          type="monotone"
          dataKey="rejections"
          stroke="#ef4444"
          strokeWidth={2}
          dot={{ fill: '#ef4444', strokeWidth: 2, r: 4 }}
          name="Rejections"
        />
      </LineChart>
    </ResponsiveContainer>
  );
};

export default ApplicationsChart;



