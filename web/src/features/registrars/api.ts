import { apiClient } from '../../lib/apiClient';
import { Registrar } from './types';

export const fetchRegistrars = async () => {
  const { data } = await apiClient.get<{ registrars: Registrar[] }>('/registrars');
  return data.registrars;
};
