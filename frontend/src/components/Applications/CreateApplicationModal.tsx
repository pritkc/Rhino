import React, { Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { useForm } from 'react-hook-form';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { apiService } from '../../services/api';
import { ApplicationFormData, ApplicationStatus } from '../../types';
import LoadingSpinner from '../UI/LoadingSpinner';

interface CreateApplicationModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const STATUS_OPTIONS = [
  { value: 'applied', label: 'Applied' },
  { value: 'under_review', label: 'Under Review' },
  { value: 'interview_scheduled', label: 'Interview Scheduled' },
  { value: 'interview_completed', label: 'Interview Completed' },
  { value: 'offer_extended', label: 'Offer Extended' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'withdrawn', label: 'Withdrawn' },
  { value: 'accepted', label: 'Accepted' },
];

const CreateApplicationModal: React.FC<CreateApplicationModalProps> = ({
  isOpen,
  onClose,
}) => {
  const queryClient = useQueryClient();
  
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
    watch,
  } = useForm<ApplicationFormData>({
    defaultValues: {
      application_date: new Date().toISOString().split('T')[0],
      current_status: 'applied' as ApplicationStatus,
      location_remote: false,
    },
  });

  const createMutation = useMutation({
    mutationFn: (data: ApplicationFormData) => apiService.createApplication(data),
    onSuccess: () => {
      toast.success('Application created successfully');
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      reset();
      onClose();
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to create application');
    },
  });

  const onSubmit = (data: ApplicationFormData) => {
    createMutation.mutate(data);
  };

  const handleClose = () => {
    reset();
    onClose();
  };

  const isRemote = watch('location_remote');

  return (
    <Transition.Root show={isOpen} as={Fragment}>
      <Dialog as="div" className="relative z-50" onClose={handleClose}>
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-300"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-200"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" />
        </Transition.Child>

        <div className="fixed inset-0 z-10 overflow-y-auto">
          <div className="flex min-h-full items-end justify-center p-4 text-center sm:items-center sm:p-0">
            <Transition.Child
              as={Fragment}
              enter="ease-out duration-300"
              enterFrom="opacity-0 translate-y-4 sm:translate-y-0 sm:scale-95"
              enterTo="opacity-100 translate-y-0 sm:scale-100"
              leave="ease-in duration-200"
              leaveFrom="opacity-100 translate-y-0 sm:scale-100"
              leaveTo="opacity-0 translate-y-4 sm:translate-y-0 sm:scale-95"
            >
              <Dialog.Panel className="relative transform overflow-hidden rounded-lg bg-white px-4 pb-4 pt-5 text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-lg sm:p-6">
                <div className="absolute right-0 top-0 pr-4 pt-4">
                  <button
                    type="button"
                    className="rounded-md bg-white text-gray-400 hover:text-gray-500"
                    onClick={handleClose}
                  >
                    <span className="sr-only">Close</span>
                    <XMarkIcon className="h-6 w-6" />
                  </button>
                </div>

                <div className="sm:flex sm:items-start">
                  <div className="w-full mt-3 text-center sm:ml-0 sm:mt-0 sm:text-left">
                    <Dialog.Title as="h3" className="text-lg font-semibold leading-6 text-gray-900">
                      Add New Application
                    </Dialog.Title>
                    
                    <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
                      {/* Company Name */}
                      <div>
                        <label htmlFor="company_name" className="label">
                          Company Name *
                        </label>
                        <input
                          type="text"
                          id="company_name"
                          className="input"
                          {...register('company_name', { 
                            required: 'Company name is required' 
                          })}
                        />
                        {errors.company_name && (
                          <p className="mt-1 text-sm text-red-600">
                            {errors.company_name.message}
                          </p>
                        )}
                      </div>

                      {/* Job Title */}
                      <div>
                        <label htmlFor="job_title" className="label">
                          Job Title *
                        </label>
                        <input
                          type="text"
                          id="job_title"
                          className="input"
                          {...register('job_title', { 
                            required: 'Job title is required' 
                          })}
                        />
                        {errors.job_title && (
                          <p className="mt-1 text-sm text-red-600">
                            {errors.job_title.message}
                          </p>
                        )}
                      </div>

                      {/* Application Date */}
                      <div>
                        <label htmlFor="application_date" className="label">
                          Application Date *
                        </label>
                        <input
                          type="date"
                          id="application_date"
                          className="input"
                          {...register('application_date', { 
                            required: 'Application date is required' 
                          })}
                        />
                        {errors.application_date && (
                          <p className="mt-1 text-sm text-red-600">
                            {errors.application_date.message}
                          </p>
                        )}
                      </div>

                      {/* Status */}
                      <div>
                        <label htmlFor="current_status" className="label">
                          Status
                        </label>
                        <select
                          id="current_status"
                          className="select"
                          {...register('current_status')}
                        >
                          {STATUS_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </div>

                      {/* Remote Toggle */}
                      <div className="flex items-center">
                        <input
                          id="location_remote"
                          type="checkbox"
                          className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                          {...register('location_remote')}
                        />
                        <label htmlFor="location_remote" className="ml-2 block text-sm text-gray-900">
                          Remote position
                        </label>
                      </div>

                      {/* Location Fields (only if not remote) */}
                      {!isRemote && (
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <label htmlFor="location_city" className="label">
                              City
                            </label>
                            <input
                              type="text"
                              id="location_city"
                              className="input"
                              {...register('location_city')}
                            />
                          </div>
                          <div>
                            <label htmlFor="location_state" className="label">
                              State
                            </label>
                            <input
                              type="text"
                              id="location_state"
                              className="input"
                              {...register('location_state')}
                            />
                          </div>
                        </div>
                      )}

                      {/* Source Platform */}
                      <div>
                        <label htmlFor="source_platform" className="label">
                          Source Platform
                        </label>
                        <input
                          type="text"
                          id="source_platform"
                          className="input"
                          placeholder="e.g., LinkedIn, Indeed, Company Website"
                          {...register('source_platform')}
                        />
                      </div>

                      {/* Job Description Link */}
                      <div>
                        <label htmlFor="job_description_link" className="label">
                          Job Description Link
                        </label>
                        <input
                          type="url"
                          id="job_description_link"
                          className="input"
                          placeholder="https://"
                          {...register('job_description_link')}
                        />
                      </div>

                      {/* Salary Range */}
                      <div>
                        <label htmlFor="salary_range" className="label">
                          Salary Range
                        </label>
                        <input
                          type="text"
                          id="salary_range"
                          className="input"
                          placeholder="e.g., $80,000 - $100,000"
                          {...register('salary_range')}
                        />
                      </div>

                      {/* Notes */}
                      <div>
                        <label htmlFor="notes" className="label">
                          Notes
                        </label>
                        <textarea
                          id="notes"
                          rows={3}
                          className="textarea"
                          placeholder="Additional notes about this application..."
                          {...register('notes')}
                        />
                      </div>

                      {/* Form Actions */}
                      <div className="mt-5 sm:mt-6 sm:grid sm:grid-flow-row-dense sm:grid-cols-2 sm:gap-3">
                        <button
                          type="submit"
                          disabled={createMutation.isPending}
                          className="btn-primary w-full sm:col-start-2"
                        >
                          {createMutation.isPending ? (
                            <>
                              <LoadingSpinner size="sm" className="mr-2" />
                              Creating...
                            </>
                          ) : (
                            'Create Application'
                          )}
                        </button>
                        <button
                          type="button"
                          className="btn-secondary w-full mt-3 sm:col-start-1 sm:mt-0"
                          onClick={handleClose}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  </div>
                </div>
              </Dialog.Panel>
            </Transition.Child>
          </div>
        </div>
      </Dialog>
    </Transition.Root>
  );
};

export default CreateApplicationModal;



