import { apiClient } from '../../lib/apiClient';

export type SubscriptionStatus = {
  isActive: boolean;
  planName?: string;
  renewalDate?: string;
};

export const getSubscriptionStatus = async () => {
  const { data } = await apiClient.get<{ status: SubscriptionStatus }>('/billing/status');
  return data.status;
};

export const createCheckoutSession = async () => {
  const { data } = await apiClient.post<{ url: string }>('/billing/checkout');
  return data.url;
};

export const createBillingPortalSession = async () => {
  const { data } = await apiClient.post<{ url: string }>('/billing/portal');
  return data.url;
};
