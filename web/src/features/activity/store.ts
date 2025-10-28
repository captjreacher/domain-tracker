import { create } from 'zustand';
import { ActivityLogEntry } from './types';

type ActivityState = {
  entries: ActivityLogEntry[];
  addEntry: (entry: ActivityLogEntry) => void;
  clear: () => void;
};

export const useActivityStore = create<ActivityState>((set) => ({
  entries: [],
  addEntry: (entry) =>
    set((state) => ({
      entries: [entry, ...state.entries].slice(0, 100),
    })),
  clear: () => set({ entries: [] }),
}));
