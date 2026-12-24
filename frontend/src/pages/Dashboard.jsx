import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Plus, Sparkles } from 'lucide-react';
import LoadingScreen from '../components/LoadingScreen';
import StatusIndicator from '../components/StatusIndicator';
import TerminalWindow from '../components/TerminalWindow';
import { useApp } from '../context/AppContext';
import { fetchDashboardStats } from '../services/api';
import { formatTimestamp } from '../utils/formatters';

export default function Dashboard() {
  const { showToast, setActiveWorkflowStep } = useApp();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setActiveWorkflowStep(null);
  }, [setActiveWorkflowStep]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchDashboardStats();
      setStats(data);
    } catch {
      showToast('Unable to load investigations from backend API.', 'error');
      setStats(null);
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) {
    return <LoadingScreen title="Loading Investigations" />;
  }

  const counts = stats?.counts || {
    total_incidents: 0,
    pending: 0,
    investigated: 0,
    critical: 0,
  };

  const recentInvestigations = (stats?.recent_incidents || []).slice(0, 5);

  const statCards = [
    { label: 'Total Investigations', value: counts.total_incidents, bg: 'bg-white' },
    { label: 'Pending', value: counts.pending, bg: 'bg-[#FFE66D]' },
    { label: 'Completed', value: counts.investigated, bg: 'bg-[#4ECDC4]' },
    { label: 'Critical', value: counts.critical, bg: 'bg-[#FF6B6B]' },
  ];

  return (
    <div className="mx-auto max-w-5xl space-y-8 py-2">
      {/* Hero inspired directly by Neo Brutalism reference */}
      <header className="relative flex flex-col items-center text-center py-4">
        <span className="pointer-events-none absolute left-8 top-4 hidden h-4 w-4 rotate-12 rounded-sm border-2 border-[#111111] bg-[#FF9F68] sm:block" aria-hidden="true" />
        <span className="pointer-events-none absolute right-12 top-6 hidden h-4 w-4 -rotate-12 rounded-sm border-2 border-[#111111] bg-[#4ECDC4] sm:block" aria-hidden="true" />
        <span className="pointer-events-none absolute right-24 bottom-2 hidden h-3.5 w-3.5 rotate-45 border-2 border-[#111111] bg-[#A78BFA] md:block" aria-hidden="true" />

        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border-[3px] border-[#111111] bg-[#FF6B6B] shadow-brutal">
          <Sparkles className="h-7 w-7 text-[#111111]" />
        </div>

        <h2 className="text-3xl sm:text-5xl font-bold tracking-tight text-[#111111]">
          AI Incident Intelligence Platform
        </h2>

        <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
          <span className="rounded-full border-2 border-[#111111] bg-white px-4 py-1 text-xs font-bold text-[#111111] shadow-brutal-sm">
            Detect
          </span>
          <span className="rounded-full border-2 border-[#111111] bg-[#A78BFA] px-4 py-1 text-xs font-bold text-[#111111] shadow-brutal-sm">
            Investigate
          </span>
          <span className="rounded-full border-2 border-[#111111] bg-[#4ECDC4] px-4 py-1 text-xs font-bold text-[#111111] shadow-brutal-sm">
            Diagnose
          </span>
        </div>
      </header>

      {/* Four Bold Stat Cards */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {statCards.map((card) => (
          <div
            key={card.label}
            className={`rounded-xl border-[2.5px] border-[#111111] px-4 py-5 text-center shadow-brutal transition-transform hover:-translate-x-[1px] hover:-translate-y-[1px] hover:shadow-brutal-lg ${card.bg}`}
          >
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#111111]/80">
              {card.label}
            </p>
            <p className="mt-2 text-4xl font-bold text-[#111111]">
              {card.value}
            </p>
          </div>
        ))}
      </div>

      {/* Recent Investigations (Last 5 only) */}
      <TerminalWindow title="Recent Investigations" headerBg="bg-[#A78BFA]">
        {recentInvestigations.length === 0 ? (
          <div className="rounded-xl border-2 border-dashed border-[#111111]/35 bg-[#FFF8EE] py-10 text-center text-sm font-medium text-[#444444]">
            No investigations available.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b-[2.5px] border-[#111111] text-[11px] font-bold uppercase tracking-wider text-[#111111]">
                  <th className="px-3 py-3">Incident</th>
                  <th className="px-3 py-3">Status</th>
                  <th className="px-3 py-3">Priority</th>
                  <th className="px-3 py-3">Created Time</th>
                  <th className="px-3 py-3 text-right">Open</th>
                </tr>
              </thead>
              <tbody className="divide-y-2 divide-[#111111]/15">
                {recentInvestigations.map((inc) => (
                  <tr key={inc.id} className="transition-colors hover:bg-[#FFF8EE]">
                    <td className="px-3 py-3 max-w-[260px] truncate font-semibold text-[#111111]">
                      <span className="mr-2 rounded-md border border-[#111111] bg-[#FFE66D] px-1.5 py-0.5 font-mono text-[10px]">
                        {inc.incident_code}
                      </span>
                      {inc.title}
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <StatusIndicator
                        label={inc.status}
                        pulse={inc.status === 'Critical' || inc.status === 'Investigating'}
                      />
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <StatusIndicator label={inc.priority} showDot={false} />
                    </td>
                    <td className="px-3 py-3 font-mono text-[11px] text-[#333333] whitespace-nowrap">
                      {formatTimestamp(inc.created_at).slice(0, 16)}
                    </td>
                    <td className="px-3 py-3 text-right whitespace-nowrap">
                      <Link
                        to={inc.report_id ? `/reports/${inc.report_id}` : `/investigate/${inc.id}`}
                        className="term-btn-accent py-1.5 px-3 text-[11px]"
                      >
                        Open <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </TerminalWindow>

      {/* Primary CTA Button */}
      <div className="flex justify-center pt-1">
        <Link
          to="/new-investigation"
          className="term-btn px-8 py-4 text-sm tracking-wider shadow-brutal-lg"
        >
          <Plus className="h-5 w-5 stroke-[2.5]" /> Start New Investigation
        </Link>
      </div>
    </div>
  );
}
