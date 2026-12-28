import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Download, FileJson, Lightbulb } from 'lucide-react';
import CausalChainView from '../components/CausalChainView';
import LoadingScreen from '../components/LoadingScreen';
import ProgressBar from '../components/ProgressBar';
import StatusIndicator from '../components/StatusIndicator';
import TerminalWindow from '../components/TerminalWindow';
import { useApp } from '../context/AppContext';
import { fetchReportById } from '../services/api';
import {
  downloadReportJSON,
  downloadReportPDF,
  formatTimestamp,
} from '../utils/formatters';

export default function InvestigationResults() {
  const { id } = useParams();
  const { showToast, setActiveWorkflowStep } = useApp();

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setActiveWorkflowStep(4);
    return () => setActiveWorkflowStep(null);
  }, [setActiveWorkflowStep]);

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchReportById(id);
      setReport(data);
    } catch {
      showToast('Report not found.', 'error');
      setReport(null);
    } finally {
      setLoading(false);
    }
  }, [id, showToast]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  if (loading) {
    return <LoadingScreen title="Opening Report" />;
  }

  if (!report) {
    return (
      <div className="mx-auto max-w-2xl">
        <TerminalWindow title="Report Not Found" headerBg="bg-[#FF6B6B]">
          <p className="py-6 text-center text-sm font-medium text-[#333333]">
            No investigations available.
          </p>
          <div className="flex justify-center">
            <Link to="/" className="term-btn">
              <ArrowLeft className="h-4 w-4" /> Return Dashboard
            </Link>
          </div>
        </TerminalWindow>
      </div>
    );
  }

  const confValue = Number(report.confidence || 0);
  const confTone =
    String(report.severity).toLowerCase() === 'critical'
      ? 'critical'
      : confValue >= 75
        ? 'primary'
        : 'warning';

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {/* Incident Information */}
      <TerminalWindow
        title="Incident Information"
        headerBg="bg-[#FFE66D]"
        badge={
          <StatusIndicator
            label={report.severity}
            pulse={String(report.severity).toLowerCase() === 'critical'}
          />
        }
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#666666]">Incident</p>
            <p className="mt-1 text-sm font-bold text-[#111111]">
              {report.incident_title || report.incident_code || report.incident_id}
            </p>
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#666666]">Service</p>
            <p className="mt-1 font-semibold text-[#111111]">{report.service || 'N/A'}</p>
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#666666]">Environment</p>
            <p className="mt-1 font-semibold text-[#111111]">{report.environment || 'N/A'}</p>
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#666666]">Generated</p>
            <p className="mt-1 font-mono text-[11px] text-[#333333]">
              {formatTimestamp(report.created_at).slice(0, 16)}
            </p>
          </div>
        </div>
      </TerminalWindow>

      {/* Root Cause & Confidence */}
      <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
        <TerminalWindow title="Root Cause" headerBg="bg-[#FF6B6B]" className="md:col-span-2">
          <div className="space-y-2">
            <p className="text-base font-bold text-[#111111]">{report.classification}</p>
            <p className="text-sm leading-relaxed text-[#222222]">
              {report.root_cause || 'No root cause summary provided.'}
            </p>
          </div>
        </TerminalWindow>

        <TerminalWindow title="Confidence Score" headerBg="bg-[#4ECDC4]">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-4xl font-bold text-[#111111]">
                {confValue.toFixed(1)}%
              </span>
              <StatusIndicator label={report.severity} showDot={false} />
            </div>
            <ProgressBar value={confValue} tone={confTone} />
          </div>
        </TerminalWindow>
      </div>

      {/* Supporting Evidence */}
      <TerminalWindow title="Supporting Evidence" headerBg="bg-[#A78BFA]">
        {(report.evidence || []).length === 0 ? (
          <p className="text-xs font-medium text-[#555555]">No evidence entries attached.</p>
        ) : (
          <ul className="space-y-3">
            {report.evidence.map((ev, idx) => {
              const isStr = typeof ev === 'string';
              return (
                <li
                  key={idx}
                  className="rounded-xl border-2 border-[#111111] bg-[#FFF8EE] px-4 py-3 font-mono text-xs text-[#111111] shadow-brutal-sm"
                >
                  {!isStr && ev.source && (
                    <span className="mr-2 inline-block rounded-full border border-[#111111] bg-[#FFE66D] px-2 py-0.5 font-sans text-[10px] font-bold uppercase tracking-wider">
                      {ev.source}
                    </span>
                  )}
                  <span className="break-words">{isStr ? ev : ev.snippet}</span>
                </li>
              );
            })}
          </ul>
        )}
      </TerminalWindow>

      {/* Investigation Timeline */}
      <TerminalWindow title="Investigation Timeline" headerBg="bg-[#FFE66D]">
        {(report.timeline || []).length === 0 ? (
          <p className="text-xs font-medium text-[#555555]">No timeline steps recorded.</p>
        ) : (
          <div className="space-y-3.5">
            {report.timeline.map((step, idx) => {
              const isStr = typeof step === 'string';
              return (
                <div key={idx} className="relative border-l-[3px] border-[#111111] pl-5 text-xs">
                  <span className="absolute -left-[7px] top-1 h-3 w-3 rounded-full border-2 border-[#111111] bg-[#4ECDC4]" />
                  <p className="text-[10px] font-bold uppercase tracking-wider text-[#555555]">
                    {isStr ? `Step ${idx + 1}` : `${step.phase || 'STEP'} · ${step.time || ''}`}
                  </p>
                  <p className="mt-0.5 text-sm font-medium text-[#111111]">
                    {isStr ? step : step.event}
                  </p>
                </div>
              );
            })}
          </div>
        )}
      </TerminalWindow>

      {/* Causal Chain */}
      <TerminalWindow title="Causal Chain" headerBg="bg-[#FFD6D6]">
        <CausalChainView chain={report.causal_chain || []} />
      </TerminalWindow>

      {/* Summary */}
      <TerminalWindow title="Summary" headerBg="bg-[#4ECDC4]">
        <pre className="whitespace-pre-wrap break-words rounded-xl border-2 border-[#111111] bg-[#FFF8EE] p-4 font-mono text-xs leading-relaxed text-[#111111]">
          {report.report_text || report.root_cause || 'No summary available.'}
        </pre>
      </TerminalWindow>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 no-print">
        <Link to="/" className="term-btn-secondary">
          <ArrowLeft className="h-4 w-4" /> Return Dashboard
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          <Link
            to={`/recommendations/${report.id}`}
            className="term-btn-accent"
          >
            <Lightbulb className="h-4 w-4" /> Recommendations
          </Link>
          <button
            type="button"
            onClick={() => {
              downloadReportJSON(report);
              showToast('Downloaded JSON report.', 'success');
            }}
            className="term-btn-secondary"
          >
            <FileJson className="h-4 w-4" /> Download JSON
          </button>
          <button
            type="button"
            onClick={() => {
              downloadReportPDF(report);
              showToast('Downloaded PDF report.', 'success');
            }}
            className="term-btn"
          >
            <Download className="h-4 w-4" /> Download PDF
          </button>
        </div>
      </div>
    </div>
  );
}
