import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import RetroNavbar from './components/RetroNavbar';
import RetroSidebar from './components/RetroSidebar';
import WorkflowStepper from './components/WorkflowStepper';
import { AppProvider, useApp } from './context/AppContext';
import Dashboard from './pages/Dashboard';
import Investigation from './pages/Investigation';
import InvestigationResults from './pages/InvestigationResults';
import Recommendations from './pages/Recommendations';
import ReportIncident from './pages/ReportIncident';
import Reports from './pages/Reports';
import Settings from './pages/Settings';

function AppShell() {
  const { crtEnabled, toast } = useApp();

  return (
    <div className={`min-h-screen text-[#111111] ${crtEnabled ? 'nb-dot-grid' : 'bg-[#FFF8EE]'}`}>
      <RetroSidebar />

      <div className="flex min-h-screen flex-col lg:pl-64">
        <RetroNavbar />
        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <WorkflowStepper />
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/new-investigation" element={<ReportIncident />} />
            <Route path="/investigate/:id" element={<Investigation />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/reports/:id" element={<InvestigationResults />} />
            <Route path="/recommendations" element={<Recommendations />} />
            <Route path="/recommendations/:id" element={<Recommendations />} />
            <Route path="/settings" element={<Settings />} />
            {/* Legacy path redirects */}
            <Route path="/new-incident" element={<Navigate to="/new-investigation" replace />} />
            <Route path="/report" element={<Navigate to="/new-investigation" replace />} />
            <Route path="/investigation" element={<Navigate to="/reports" replace />} />
            <Route path="/results/:id" element={<Navigate to="/reports" replace />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>

      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 max-w-sm rounded-xl border-[2.5px] border-[#111111] px-4 py-3 text-xs font-bold text-[#111111] shadow-brutal no-print ${
            toast.type === 'error'
              ? 'bg-[#FF6B6B]'
              : toast.type === 'success'
                ? 'bg-[#4ECDC4]'
                : 'bg-[#FFE66D]'
          }`}
          role="status"
        >
          {toast.message}
        </div>
      )}
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </AppProvider>
  );
}
