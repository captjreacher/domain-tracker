import axios from 'axios';
import { env } from './env';
import { supabaseClient } from './supabaseClient';

export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  withCredentials: true,
});

apiClient.interceptors.request.use(async (config) => {
  const {
    data: { session },
  } = await supabaseClient.auth.getSession();

  if (session?.access_token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }

  return config;
});
