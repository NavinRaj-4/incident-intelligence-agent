import { createContext, useCallback, useContext, useEffect, useState } from 'react';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [crtEnabled, setCrtEnabled] = useState(true);
  const [flickerEnabled, setFlickerEnabled] = useState(true);
  const [toast, setToast] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  // Optional override used by Investigation page to advance Step 2 -> Step 3
  const [activeWorkflowStep, setActiveWorkflowStep] = useState(null);

  const showToast = useCallback((message, type = 'info') => {
    setToast({ message, type, id: Date.now() });
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 3800);
    return () => clearTimeout(timer);
  }, [toast]);

  return (
    <AppContext.Provider
      value={{
        crtEnabled,
        setCrtEnabled,
        flickerEnabled,
        setFlickerEnabled,
        toast,
        showToast,
        sidebarOpen,
        setSidebarOpen,
        activeWorkflowStep,
        setActiveWorkflowStep,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
