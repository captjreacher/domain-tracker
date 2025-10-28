import { useCallback } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { DomainSearchPayload, DomainSearchResponse } from './types';
import { exportDomains, searchDomains } from './api';

const DOMAIN_SEARCH_KEY = ['domain-search'];

export const useDomainSearch = () => {
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationKey: DOMAIN_SEARCH_KEY,
    mutationFn: searchDomains,
    onError: (error: unknown) => {
      console.error(error);
      toast.error('Unable to fetch domain availability. Please try again.');
    },
  });

  const triggerSearch = useCallback(
    async (payload: DomainSearchPayload) => {
      const result = await mutation.mutateAsync(payload);
      queryClient.setQueryData(DOMAIN_SEARCH_KEY, result);
      return result;
    },
    [mutation, queryClient],
  );

  const exportResult = useCallback(
    async (format: 'csv' | 'json', payload: DomainSearchPayload) => {
      try {
        const blob = await exportDomains(format, payload);
        return blob;
      } catch (error) {
        console.error(error);
        toast.error('Unable to export results.');
        throw error;
      }
    },
    [],
  );

  const getCachedResult = () => queryClient.getQueryData<DomainSearchResponse>(DOMAIN_SEARCH_KEY) ?? null;

  return {
    triggerSearch,
    exportResult,
    getCachedResult,
    ...mutation,
  };
};
