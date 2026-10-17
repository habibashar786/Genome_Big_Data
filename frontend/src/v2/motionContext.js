import { createContext, useContext } from 'react';

export const MotionPreferencesContext = createContext(null);

export function useMotionPreferences() {
  const context = useContext(MotionPreferencesContext);
  if (!context) throw new Error('useMotionPreferences must be used inside MotionPreferencesProvider');
  return context;
}

