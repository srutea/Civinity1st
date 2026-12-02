import { create } from 'zustand';

interface SelectedLocation {
  label: string;
  latitude: number;
  longitude: number;
}

interface AppState {
  language: 'bn' | 'en';
  selectedLocation: SelectedLocation;
  setLanguage: (language: 'bn' | 'en') => void;
  setSelectedLocation: (location: SelectedLocation) => void;
}

export const useAppStore = create<AppState>((set) => ({
  language: 'bn',
  selectedLocation: {
    label: 'Dhaka, Bangladesh',
    latitude: 23.8103,
    longitude: 90.4125,
  },
  setLanguage: (language) => set({ language }),
  setSelectedLocation: (selectedLocation) => set({ selectedLocation }),
}));
