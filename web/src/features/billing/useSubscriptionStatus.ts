import { useMutation, useQuery } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { createBillingPortalSession, createCheckoutSession, getSubscriptionStatus } from './api';

export const useSubscriptionStatus = () => {
  const query = useQuery({
    queryKey: ['subscription-status'],
    queryFn: getSubscriptionStatus,
    staleTime: 1000 * 60,
  });

  const checkoutMutation = useMutation({
    mutationFn: createCheckoutSession,
    onSuccess: (url) => {
      window.location.href = url;
    },
    onError: (error: unknown) => {
      console.error(error);
      toast.error('Unable to start checkout.');
    },
  });

  const portalMutation = useMutation({
    mutationFn: createBillingPortalSession,
    onSuccess: (url) => {
      window.location.href = url;
    },
    onError: (error: unknown) => {
      console.error(error);
      toast.error('Unable to open billing portal.');
    },
  });

  return {
    status: query.data,
    isLoading: query.isLoading,
    refresh: () => query.refetch(),
    startCheckout: checkoutMutation.mutateAsync,
    openBillingPortal: portalMutation.mutateAsync,
  };
};
