import React from 'react';
import { ArrowUpIcon, ArrowDownIcon } from '@heroicons/react/24/solid';
import clsx from 'clsx';

type ColorType = 'blue' | 'green' | 'yellow' | 'red' | 'purple' | 'indigo';
type ChangeType = 'positive' | 'negative' | 'neutral';

interface StatsCardProps {
  title: string;
  value: string | number;
  icon: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  color: ColorType;
  change?: string;
  changeType?: ChangeType;
}

const colorClasses: Record<ColorType, string> = {
  blue: 'bg-blue-500 text-white',
  green: 'bg-green-500 text-white',
  yellow: 'bg-yellow-500 text-white',
  red: 'bg-red-500 text-white',
  purple: 'bg-purple-500 text-white',
  indigo: 'bg-indigo-500 text-white',
};

const changeColorClasses: Record<ChangeType, string> = {
  positive: 'text-green-600',
  negative: 'text-red-600',
  neutral: 'text-gray-600',
};

const StatsCard: React.FC<StatsCardProps> = ({
  title,
  value,
  icon: Icon,
  color,
  change,
  changeType = 'neutral',
}) => {
  return (
    <div className="card p-5">
      <div className="flex items-center">
        <div className="flex-shrink-0">
          <div className={clsx('p-3 rounded-lg', colorClasses[color])}>
            <Icon className="h-6 w-6" />
          </div>
        </div>
        <div className="ml-5 w-0 flex-1">
          <dl>
            <dt className="text-sm font-medium text-gray-500 truncate">
              {title}
            </dt>
            <dd className="flex items-baseline">
              <div className="text-2xl font-semibold text-gray-900">
                {value}
              </div>
              {change && (
                <div className={clsx(
                  'ml-2 flex items-baseline text-sm font-semibold',
                  changeColorClasses[changeType]
                )}>
                  {changeType === 'positive' && (
                    <ArrowUpIcon className="h-3 w-3 mr-0.5 flex-shrink-0" />
                  )}
                  {changeType === 'negative' && (
                    <ArrowDownIcon className="h-3 w-3 mr-0.5 flex-shrink-0" />
                  )}
                  {change}
                </div>
              )}
            </dd>
          </dl>
        </div>
      </div>
    </div>
  );
};

export default StatsCard;
export type { StatsCardProps, ColorType, ChangeType };