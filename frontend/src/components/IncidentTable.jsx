import { Link } from 'react-router-dom';
import { ArrowRight, FilePlus2, FileSearch } from 'lucide-react';
import StatusIndicator from './StatusIndicator';
import { formatTimestamp } from '../utils/formatters';

export default function IncidentTable({ incidents = [], compact = false }) {
  if (!incidents.length) {
    return (
      <div className="flex flex-col items-center justify-center gap-3 border border-dashed border-[#00FF66]/35 bg-[#050505] py-10 px-4 text-center">
        <p className="text-xs uppercase tracking-widest text-[#9EFFA8]/75">
          No incidents found in data/incidents.json.
        </p>
        <Link to="/new-incident" className="term-btn">
          <FilePlus2 className="h-3.5 w-3.5" /> New Incident
        </Link>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[680px] border-collapse text-left text-xs">
        <thead>
          <tr className="border-b border-[#00FF66]/40 bg-[#0a0f0b] text-[10px] uppercase tracking-[0.16em] text-[#9EFFA8]">
            <th className="px-3 py-2.5">ID</th>
            <th className="px-3 py-2.5">Incident</th>
            <th className="px-3 py-2.5">Service</th>
            {!compact && <th className="px-3 py-2.5">Env</th>}
            <th className="px-3 py-2.5">Priority</th>
            <th className="px-3 py-2.5">Status</th>
            {!compact && <th className="px-3 py-2.5">Submitted</th>}
            <th className="px-3 py-2.5 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#00FF66]/15">
          {incidents.map((inc) => (
            <tr key={inc.id} className="transition-colors hover:bg-[#00FF66]/5">
              <td className="px-3 py-2.5 font-semibold text-[#00D9FF] whitespace-nowrap">
                {inc.incident_code || inc.id}
              </td>
              <td className="px-3 py-2.5 text-[#9EFFA8] max-w-[260px] truncate">
                <Link to={`/incidents/${inc.id}`} className="hover:text-[#00FF66] hover:underline">
                  {inc.title}
                </Link>
              </td>
              <td className="px-3 py-2.5 text-[#9EFFA8]/90 whitespace-nowrap">{inc.service}</td>
              {!compact && (
                <td className="px-3 py-2.5 text-[#9EFFA8]/75 whitespace-nowrap">
                  {inc.environment}
                </td>
              )}
              <td className="px-3 py-2.5 whitespace-nowrap">
                <StatusIndicator label={inc.priority} showDot={false} />
              </td>
              <td className="px-3 py-2.5 whitespace-nowrap">
                <StatusIndicator
                  label={inc.status}
                  pulse={inc.status === 'Critical' || inc.status === 'Investigating'}
                />
              </td>
              {!compact && (
                <td className="px-3 py-2.5 text-[11px] text-[#9EFFA8]/70 whitespace-nowrap">
                  {formatTimestamp(inc.created_at).slice(0, 16)}
                </td>
              )}
              <td className="px-3 py-2.5 text-right whitespace-nowrap">
                <div className="inline-flex items-center gap-2">
                  <Link
                    to={`/incidents/${inc.id}`}
                    className="inline-flex items-center gap-1 border border-[#00FF66]/45 px-2 py-1 text-[10px] uppercase tracking-wider text-[#00FF66] hover:bg-[#00FF66] hover:text-[#050505]"
                  >
                    Open <ArrowRight className="h-3 w-3" />
                  </Link>
                  {inc.report_id && (
                    <Link
                      to={`/results/${inc.report_id}`}
                      className="inline-flex items-center gap-1 border border-[#00D9FF]/50 px-2 py-1 text-[10px] uppercase tracking-wider text-[#00D9FF] hover:bg-[#00D9FF] hover:text-[#050505]"
                    >
                      <FileSearch className="h-3 w-3" /> Result
                    </Link>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
