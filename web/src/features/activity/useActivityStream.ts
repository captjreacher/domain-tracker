import { useEffect } from 'react';
import toast from 'react-hot-toast';
import { env } from '../../lib/env';
import { useActivityStore } from './store';
import { ActivityLogEntry } from './types';

export const useActivityStream = () => {
  const addEntry = useActivityStore((state) => state.addEntry);

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.EventSource === 'undefined') {
      return;
    }

    const source = new EventSource(`${env.apiBaseUrl}/activity/stream`, { withCredentials: true });

    source.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data) as ActivityLogEntry;
        addEntry(payload);
      } catch (error) {
        console.error('Failed to parse activity payload', error);
      }
    };

    source.onerror = (error) => {
      console.error('Activity stream connection lost', error);
      toast.error('Disconnected from activity stream');
      source.close();
    };

    return () => {
      source.close();
    };
  }, [addEntry]);
};
