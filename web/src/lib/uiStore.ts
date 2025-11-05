import { create } from 'zustand';

const getInitialTheme = () => {
  if (typeof window === "undefined") {
    return 'dark';
  }

type UIStoreState = {
  isSidebarOpen: boolean;
  toggleSidebar: () => void;
  isLogPanelOpen: boolean;
  toggleLogPanel: () => void;
  theme: ThemePreference;
  setTheme: (theme: ThemePreference) => void;
};

const getInitialTheme = (): ThemePreference => {
  if (typeof window === 'undefined') {
    return 'light';
  }

  const stored = window.localStorage.getItem('ui-theme');
  if (stored === 'light' || stored === 'dark') {
    return stored;
  }

  if (window.matchMedia?.('(prefers-color-scheme: dark)').matches) {
    return 'dark';
  }

  return 'light';
};

export const useUIStore = create<UIStoreState>((set) => ({
  isSidebarOpen: false,
  toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
  isLogPanelOpen: false,
  toggleLogPanel: () => set((state) => ({ isLogPanelOpen: !state.isLogPanelOpen })),
  theme: getInitialTheme(),
  setTheme: (theme) => {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem('ui-theme', theme);
    }
    set({ theme });
  },
}));
