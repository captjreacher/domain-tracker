import { apiClient } from '../../lib/apiClient';
import { DomainSearchPayload, DomainSearchResponse } from './types';

export const searchDomains = async (payload: DomainSearchPayload) => {
  const { data } = await apiClient.post<DomainSearchResponse>('/domains/search', payload);
  return data;
};

export const exportDomains = async (format: 'csv' | 'json', payload: DomainSearchPayload) => {
  const response = await apiClient.post(`/domains/export/${format}`, payload, {
    responseType: 'blob',
  });
  return response.data as Blob;
};
