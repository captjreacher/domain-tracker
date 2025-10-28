import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

export type RegistrarState = {
  selected: string[];
  setSelected: (registrars: string[]) => void;
};

const storage = createJSONStorage(() => (typeof window !== 'undefined' ? window.localStorage : undefined));

export const useRegistrarStore = create<RegistrarState>()(
  persist(
    (set) => ({
      selected: [],
      setSelected: (registrars) => set({ selected: registrars }),
    }),
    {
      name: 'registrar-store',
      storage,
    },
  ),
);
