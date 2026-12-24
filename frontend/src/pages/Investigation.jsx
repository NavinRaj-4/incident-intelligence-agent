import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Check, Loader2 } from 'lucide-react';
import ProgressBar from '../components/ProgressBar';
import TerminalWindow from '../components/TerminalWindow';
import TypingAnimation from '../components/TypingAnimation';
import { useApp } from '../context/AppContext';
import { investigateIncident } from '../services/api';

const STAGES = [
  { key: 'upload', label: 'Uploading Logs', message: 'Persisting incident log stream...' },
  { key: 'read', label: 'Reading Logs', message: 'Parsing log lines and timestamps...' },
  { key: 'ai', label: 'Waiting for AI Analysis', message: 'Awaiting diagnosis from AI endpoint...' },
  { key: 'report', label: 'Generating Report', message: 'Writing final investigation report...' },
];

export default function Investigation() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { setActiveWorkflowStep, showToast } = useApp();

  const [stageIdx, setStageIdx] = useState(0);
  const [progress, setProgress] = useState(18);
  const [error, setError] = useState('');
  const startedRef = useRef(false);

  useEffect(() => {
    if (!id || startedRef.current) return;
    startedRef.current = true;

    let cancelled = false;
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

    async function run() {
      try {
        setActiveWorkflowStep(2);
        setStageIdx(0);
        setProgress(22);
        await wait(550);
        if (cancelled) return;

        setStageIdx(1);
        setProgress(48);
        await wait(550);
        if (cancelled) return;

        setActiveWorkflowStep(3);
        setStageIdx(2);
        setProgress(72);

        const report = await investigateIncident(id);
        if (cancelled) return;

        setStageIdx(3);
        setProgress(100);
        await wait(700);
        if (cancelled) return;

        navigate(`/reports/${report.id}`, { replace: true });
      } catch (err) {
        if (cancelled) return;
        const msg = err.response?.data?.detail || 'Investigation request failed.';
        setError(msg);
        showToast(msg, 'error');
      }
    }

    run();

    return () => {
      cancelled = true;
      startedRef.current = false;
      setActiveWorkflowStep(null);
    };
  }, [id, navigate, setActiveWorkflowStep, showToast]);

  return (
    <div className="mx-auto max-w-xl py-6">
      <TerminalWindow title="Investigation Progress" headerBg="bg-[#A78BFA]">
        <div className="space-y-6 py-2">
          <ProgressBar
            value={progress}
            label={error ? 'Halted' : 'Progress'}
            tone={error ? 'critical' : 'primary'}
            sublabel={`${progress}%`}
          />

          <ul className="space-y-3">
            {STAGES.map((stage, idx) => {
              const isDone = idx < stageIdx || progress === 100;
              const isActive = idx === stageIdx && !isDone && !error;

              return (
                <li
                  key={stage.key}
                  className={`flex items-center justify-between rounded-xl border-[2.5px] border-[#111111] px-4 py-3 text-xs font-bold uppercase tracking-wider text-[#111111] transition-all ${
                    isDone
                      ? 'bg-[#4ECDC4] shadow-brutal-sm'
                      : isActive
                        ? 'bg-[#FFE66D] shadow-brutal -translate-x-[1px] -translate-y-[1px]'
                        : 'bg-[#FFF8EE] opacity-65'
                  }`}
                >
                  <span>{stage.label}</span>
                  {isDone ? (
                    <span className="flex h-6 w-6 items-center justify-center rounded-full border-2 border-[#111111] bg-white">
                      <Check className="h-3.5 w-3.5 stroke-[3] text-[#111111]" />
                    </span>
                  ) : isActive ? (
                    <Loader2 className="h-5 w-5 animate-spin text-[#111111]" />
                  ) : (
                    <span className="font-mono text-[10px]">•••</span>
                  )}
                </li>
              );
            })}
          </ul>

          {error ? (
            <div className="space-y-3 rounded-xl border-[2.5px] border-[#111111] bg-[#FFD6D6] p-4 text-xs font-bold text-[#111111] shadow-brutal-sm">
              <p>{error}</p>
              <Link to="/" className="term-btn-secondary">
                Return Dashboard
              </Link>
            </div>
          ) : (
            <div className="rounded-xl border-2 border-[#111111] bg-[#FFF8EE] px-4 py-3 font-mono text-xs text-[#111111]">
              <TypingAnimation
                key={stageIdx}
                text={STAGES[stageIdx]?.message || 'Finalizing report...'}
                speed={22}
                showCursor
              />
            </div>
          )}
        </div>
      </TerminalWindow>
    </div>
  );
}
