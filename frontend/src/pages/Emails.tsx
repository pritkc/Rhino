import React from 'react';

const Emails: React.FC = () => {
  return (
    <div className="space-y-6">
      <div className="md:flex md:items-center md:justify-between">
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold leading-7 text-gray-900 sm:truncate sm:text-3xl sm:tracking-tight">
            Emails
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            View and manage emails related to your job applications
          </p>
        </div>
      </div>

      <div className="card p-8 text-center">
        <div className="mx-auto h-12 w-12 text-gray-400 mb-4">
          <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 7.89a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">Email Management</h3>
        <p className="text-gray-600 mb-4">
          This feature is coming soon! You'll be able to view and manage all emails related to your job applications.
        </p>
        <p className="text-sm text-gray-500">
          Features will include email filtering, AI-powered categorization, and automatic linking to applications.
        </p>
      </div>
    </div>
  );
};

export default Emails;



