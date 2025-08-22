import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  PlusIcon, 
  ArrowPathIcon,
  DocumentArrowDownIcon,
  Cog6ToothIcon,
} from '@heroicons/react/24/outline';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../../services/api';
import toast from 'react-hot-toast';
import LoadingSpinner from '../UI/LoadingSpinner';

const QuickActions: React.FC = () => {
  const [isSyncing, setIsSyncing] = useState(false);
  const queryClient = useQueryClient();

  const syncEmailsMutation = useMutation({
    mutationFn: () => apiService.syncEmails(),
    onSuccess: () => {
      toast.success('Email sync started successfully');
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      queryClient.invalidateQueries({ queryKey: ['emails'] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to sync emails');
    },
    onSettled: () => {
      setIsSyncing(false);
    },
  });

  const handleSyncEmails = () => {
    setIsSyncing(true);
    syncEmailsMutation.mutate();
  };

  return (
    <div className="flex space-x-3">
      {/* Sync Emails */}
      <button
        onClick={handleSyncEmails}
        disabled={isSyncing}
        className="btn-secondary"
      >
        {isSyncing ? (
          <LoadingSpinner size="sm" className="mr-2" />
        ) : (
          <ArrowPathIcon className="h-4 w-4 mr-2" />
        )}
        Sync Emails
      </button>

      {/* Add Application */}
      <Link to="/applications?action=create" className="btn-primary">
        <PlusIcon className="h-4 w-4 mr-2" />
        Add Application
      </Link>

      {/* Export Data */}
      <button
        className="btn-secondary"
        onClick={() => {
          toast('Export feature coming soon!', {
            icon: 'ℹ️',
            duration: 3000,
          });
        }}
      >
        <DocumentArrowDownIcon className="h-4 w-4 mr-2" />
        Export
      </button>

      {/* Settings */}
      <Link to="/settings" className="btn-secondary">
        <Cog6ToothIcon className="h-4 w-4 mr-2" />
        Settings
      </Link>
    </div>
  );
};

export default QuickActions;