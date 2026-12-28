import { useEffect, useState } from 'react';
import { Menu } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import { useApp } from '../context/AppContext';

const ROUTE_TITLES = {
  '/': 'Dashboard',
  '/new-investigation': 'New Investigation',
  '/reports': 'Reports',
  '/recommendations': 'Recommendations',
  '/settings': 'Settings',
};

const getISTTime = () =>
  new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).format(new Date());

export default function RetroNavbar() {
  const { setSidebarOpen } = useApp();
  const { pathname } = useLocation();
  const [clock, setClock] = useState(getISTTime);

  useEffect(() => {
    const t = setInterval(() => setClock(getISTTime()), 1000);
    return () => clearInterval(t);
  }, []);

  const title =
    ROUTE_TITLES[pathname] ||
    (pathname.startsWith('/investigate/')
      ? 'Investigation'
      : pathname.startsWith('/reports/')
        ? 'Investigation Report'
        : pathname.startsWith('/recommendations/')
          ? 'Recommendations'
          : 'AI Incident Intelligence');

  return (
    <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b-[2.5px] border-[#111111] bg-white px-4 py-3.5 sm:px-8 no-print">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={() => setSidebarOpen(true)}
          className="rounded-lg border-[2.5px] border-[#111111] bg-[#FFE66D] p-1.5 text-[#111111] shadow-brutal-sm lg:hidden"
          aria-label="Open menu"
        >
          <Menu className="h-4 w-4" />
        </button>
        <h1 className="truncate text-lg font-bold tracking-tight text-[#111111]">
          {title}
        </h1>
      </div>

      <span className="shrink-0 rounded-full border-2 border-[#111111] bg-[#FFE66D] px-3 py-1 font-mono text-[11px] font-bold text-[#111111] shadow-brutal-sm">
        {clock} IST
      </span>
    </header>
  );
}
