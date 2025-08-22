import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { apiService } from '../services/api';
import LoadingSpinner from '../components/UI/LoadingSpinner';
import ApplicationsTable from '../components/Applications/ApplicationsTable';
import ApplicationsFilters from '../components/Applications/ApplicationsFilters';
import CreateApplicationModal from '../components/Applications/CreateApplicationModal';
import { ApplicationStatus, DashboardFilters } from '../types';

const Applications: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(
    searchParams.get('action') === 'create'
  );
  
  // Helper function to safely get search param
  const getSearchParam = (key: string): string | undefined => {
    const value = searchParams.get(key);
    return value || undefined;
  };
  
  // Filter state
  const [filters, setFilters] = useState<DashboardFilters>({
    search: getSearchParam('search') || '',
    status: getSearchParam('status') ? [getSearchParam('status') as ApplicationStatus] : undefined,
    companies: getSearchParam('company') ? [getSearchParam('company')!] : undefined,
  });

  // Pagination state
  const [page, setPage] = useState(1);
  const [perPage] = useState(20);

  // Fetch applications
  const { data: applicationsData, isLoading, error } = useQuery({
    queryKey: ['applications', page, perPage, filters],
    queryFn: () => apiService.getApplications({
      page,
      per_page: perPage,
      search: filters.search,
      status: filters.status?.[0],
      company: filters.companies?.[0],
    }),
  });

  const handleFilterChange = (newFilters: DashboardFilters) => {
    setFilters(newFilters);
    setPage(1); // Reset to first page when filters change
    
    // Update URL params
    const params = new URLSearchParams();
    if (newFilters.search) params.set('search', newFilters.search);
    if (newFilters.status?.[0]) params.set('status', newFilters.status[0]);
    if (newFilters.companies?.[0]) params.set('company', newFilters.companies[0]);
    setSearchParams(params);
  };

  const handleCreateModalClose = () => {
    setIsCreateModalOpen(false);
    // Remove action param from URL
    const params = new URLSearchParams(searchParams);
    params.delete('action');
    setSearchParams(params);
  };

  if (error) {
    return (
      <div className="text-center py-12">
        <div className="text-red-600 mb-4">
          <svg className="mx-auto h-12 w-12" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">Error loading applications</h3>
        <p className="text-gray-600">Please try refreshing the page</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold leading-7 text-gray-900 sm:truncate sm:text-3xl sm:tracking-tight">
            Applications
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage and track all your job applications
          </p>
        </div>
        <div className="mt-4 flex md:ml-4 md:mt-0">
          <button
            onClick={() => setIsCreateModalOpen(true)}
            className="btn-primary"
          >
            Add Application
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-6">
        <ApplicationsFilters
          filters={filters}
          onFiltersChange={handleFilterChange}
        />
      </div>

      {/* Applications Table */}
      <div className="card">
        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <LoadingSpinner size="lg" />
          </div>
        ) : (
          <ApplicationsTable
            applications={applicationsData?.items || []}
            totalPages={applicationsData?.pages || 1}
            currentPage={page}
            onPageChange={setPage}
            totalItems={applicationsData?.total || 0}
          />
        )}
      </div>

      {/* Create Application Modal */}
      <CreateApplicationModal
        isOpen={isCreateModalOpen}
        onClose={handleCreateModalClose}
      />
    </div>
  );
};

export default Applications;