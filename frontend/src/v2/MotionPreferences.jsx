import { useEffect, useMemo, useState } from 'react';
import { MotionConfig, useReducedMotion } from 'motion/react';
import { MotionPreferencesContext } from './motionContext';

const MODES = ['full', 'reduced', 'focus', 'static'];

export function MotionPreferencesProvider({ children }) {
  const systemReduced = useReducedMotion();
  const [mode, setModeState] = useState(() => {
    const saved = window.localStorage.getItem('genomeflow-motion-mode');
    return MODES.includes(saved) ? saved : 'full';
  });

  const setMode = (nextMode) => {
    if (!MODES.includes(nextMode)) return;
    window.localStorage.setItem('genomeflow-motion-mode', nextMode);
    setModeState(nextMode);
  };

  const effectiveMode = systemReduced && mode === 'full' ? 'reduced' : mode;
  const reduced = effectiveMode !== 'full';
  const staticMode = effectiveMode === 'static';
  const ambient = effectiveMode === 'full';
  const value = useMemo(
    () => ({ mode, setMode, effectiveMode, reduced, staticMode, ambient, systemReduced }),
    [mode, effectiveMode, reduced, staticMode, ambient, systemReduced],
  );

  useEffect(() => {
    document.documentElement.dataset.motion = effectiveMode;
  }, [effectiveMode]);

  return (
    <MotionPreferencesContext.Provider value={value}>
      <MotionConfig reducedMotion={reduced ? 'always' : 'user'}>
        {children}
      </MotionConfig>
    </MotionPreferencesContext.Provider>
  );
}

