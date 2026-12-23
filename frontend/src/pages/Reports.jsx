import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Eye, Search, Trash2 } from 'lucide-react';
import LoadingScreen from '../components/LoadingScreen';
import StatusIndicator from '../components/StatusIndicator';
import TerminalWindow from '../components/TerminalWindow';
import { useApp } from '../context/AppContext';
import { deleteReport, fetchIncidents, fetchReports } from '../services/api';
import { downloadReportPDF, formatShortDate } from '../utils/formatters';

export default function Reports() {
  const { showToast, setActiveWorkflowStep } = useApp();
  const [reports, setReports] = useState([]);
  const [priorityByIncident, setPriorityByIncident] = useState({});
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setActiveWorkflowStep(null);
  }, [setActiveWorkflowStep]);

  const loadReports = useCallback(async () => {
    setLoading(true);
    try {
      const [reportList, incidentList] = await Promise.all([
        fetchReports({ search: search || undefined }),
        fetchIncidents(),
      ]);
      const pMap = {};
      incidentList.forEach((inc) => {
        pMap[inc.id] = inc.priority;
      });
      setPriorityByIncident(pMap);
      setReports(reportList);
    } catch {
      showToast('Failed to load reports from backend.', 'error');
    } finally {
      setLoading(false);
    }
  }, [search, showToast]);

  useEffect(() => {
    const t = setTimeout(loadReports, 160);
    return () => clearTimeout(t);
  }, [loadReports]);

  const handleDelete = async (rep) => {
    if (!window.confirm('Delete this report?')) return;
    try {
      await deleteReport(rep.id);
      setReports((prev) => prev.filter((item) => item.id !== rep.id));
      showToast('Report deleted.', 'info');
    } catch {
      showToast('Failed to delete report.', 'error');
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      <div className="relative max-w-md">
        <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#111111]" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search reports..."
          className="term-input pl-10 rounded-full"
        />
      </div>

      <TerminalWindow title="Reports" headerBg="bg-[#A78BFA]">
        {loading ? (
          <LoadingScreen compact title="Loading Reports" />
        ) : reports.length === 0 ? (
          <div className="rounded-xl border-2 border-dashed border-[#111111]/35 bg-[#FFF8EE] py-12 text-center text-sm font-medium text-[#444444]">
            No investigations available.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b-[2.5px] border-[#111111] text-[11px] font-bold uppercase tracking-wider text-[#111111]">
                  <th className="px-3 py-3">Incident</th>
                  <th className="px-3 py-3">Priority</th>
                  <th className="px-3 py-3">Status</th>
                  <th className="px-3 py-3">Date</th>
                  <th className="px-3 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y-2 divide-[#111111]/15">
                {reports.map((rep) => {
                  const priority = priorityByIncident[rep.incident_id] || rep.severity || 'Info';
                  return (
                    <tr key={rep.id} className="transition-colors hover:bg-[#FFF8EE]">
                      <td className="px-3 py-3 max-w-[260px] truncate font-semibold text-[#111111]">
                        {rep.incident_title || rep.incident_code || rep.incident_id}
                      </td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        <StatusIndicator label={priority} showDot={false} />
                      </td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        <StatusIndicator
                          label={rep.status || 'Completed'}
                          pulse={rep.status === 'Critical'}
                        />
                      </td>
                      <td className="px-3 py-3 font-mono text-[11px] text-[#333333] whitespace-nowrap">
                        {formatShortDate(rep.created_at)}
                      </td>
                      <td className="px-3 py-3 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-2">
                          <Link
                            to={`/reports/${rep.id}`}
                            className="term-btn-accent py-1.5 px-3 text-[10px]"
                          >
                            <Eye className="h-3.5 w-3.5" /> Open Report
                          </Link>
                          <button
                            type="button"
                            onClick={() => downloadReportPDF(rep)}
                            className="term-btn-secondary py-1.5 px-3 text-[10px]"
                          >
                            <Download className="h-3.5 w-3.5" /> Download
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDelete(rep)}
                            className="term-btn-critical py-1.5 px-3 text-[10px]"
                          >
                            <Trash2 className="h-3.5 w-3.5" /> Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </TerminalWindow>
    </div>
  );
}
