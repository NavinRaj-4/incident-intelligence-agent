import { NavLink } from 'react-router-dom';
import {
  FilePlus2,
  FileText,
  LayoutDashboard,
  Lightbulb,
  Settings,
  Sparkles,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';

const MENU_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, exact: true, activeBg: 'bg-[#FFE66D]' },
  { to: '/new-investigation', label: 'New Investigation', icon: FilePlus2, activeBg: 'bg-[#FF6B6B]' },
  { to: '/reports', label: 'Reports', icon: FileText, activeBg: 'bg-[#A78BFA]' },
  { to: '/recommendations', label: 'Recommendations', icon: Lightbulb, activeBg: 'bg-[#FF9F68]' },
  { to: '/settings', label: 'Settings', icon: Settings, activeBg: 'bg-[#4ECDC4]' },
];

export default function RetroSidebar() {
  const { sidebarOpen, setSidebarOpen } = useApp();

  const navContent = (
    <div className="flex h-full flex-col border-r-[2.5px] border-[#111111] bg-[#FFD6D6]">
      {/* Brand */}
      <div className="flex items-center justify-between border-b-[2.5px] border-[#111111] bg-[#FFE66D] px-5 py-5">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border-[2.5px] border-[#111111] bg-[#FF6B6B] shadow-brutal-sm">
            <Sparkles className="h-5 w-5 text-[#111111]" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-base font-bold leading-tight text-[#111111]">
              AIIP
            </p>
            <p className="truncate text-[11px] font-medium text-[#111111]/75">
              Incident Studio
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          className="rounded-lg border-2 border-[#111111] bg-white p-1.5 text-[#111111] shadow-brutal-sm lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Menu items */}
      <nav className="flex-1 space-y-3 px-4 py-6">
        {MENU_ITEMS.map(({ to, label, icon: Icon, exact, activeBg }) => (
          <NavLink
            key={to}
            to={to}
            end={exact}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl border-[2.5px] border-[#111111] px-4 py-3 text-xs font-bold uppercase tracking-wider text-[#111111] transition-all duration-150 ${
                isActive
                  ? `${activeBg} shadow-brutal -translate-x-[1px] -translate-y-[1px]`
                  : 'bg-white shadow-brutal-sm hover:bg-[#FFF8EE] hover:-translate-x-[1px] hover:-translate-y-[1px] hover:shadow-brutal'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Playful footer pill */}
      <div className="border-t-[2.5px] border-[#111111] bg-[#FFF8EE] px-3.5 py-3">
        <div className="rounded-xl border-2 border-[#111111] bg-[#4ECDC4] px-2.5 py-2 text-center text-[10px] font-bold uppercase leading-snug tracking-wider text-[#111111] shadow-brutal-sm">
          Detect → Investigate → Diagnose → Remediate → Approve
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block lg:w-64 no-print">
        {navContent}
      </aside>
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden no-print">
          <div className="fixed inset-0 bg-black/50" onClick={() => setSidebarOpen(false)} />
          <aside className="relative z-50 w-64 max-w-[82vw]">{navContent}</aside>
        </div>
      )}
    </>
  );
}
