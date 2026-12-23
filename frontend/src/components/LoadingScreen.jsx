import { useEffect, useState } from 'react';
import ProgressBar from './ProgressBar';
import TypingAnimation from './TypingAnimation';

export default function LoadingScreen({
  title = 'LOADING',
  steps = ['Fetching latest records...', 'Preparing workspace...'],
  compact = false,
}) {
  const [progress, setProgress] = useState(18);
  const [stepIdx, setStepIdx] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setProgress((prev) => (prev >= 94 ? 94 : prev + 9));
    }, 180);
    const stepTimer = setInterval(() => {
      setStepIdx((prev) => (prev + 1 < steps.length ? prev + 1 : prev));
    }, 520);
    return () => {
      clearInterval(timer);
      clearInterval(stepTimer);
    };
  }, [steps.length]);

  return (
    <div
      className={`flex flex-col items-center justify-center ${
        compact ? 'py-12 px-4' : 'min-h-[55vh] px-6'
      }`}
    >
      <div className="term-card w-full max-w-md bg-white p-6 shadow-brutal-lg">
        <div className="mb-3 flex items-center justify-between text-xs font-bold uppercase tracking-wider text-[#111111]">
          <span>{title}</span>
          <span className="rounded-full border-2 border-[#111111] bg-[#FFE66D] px-2 py-0.5 font-mono text-[10px]">
            {progress}%
          </span>
        </div>
        <ProgressBar value={progress} tone="primary" />
        <div className="mt-4 min-h-[1.5rem] font-mono text-xs text-[#333333]">
          <TypingAnimation key={stepIdx} text={steps[stepIdx]} speed={18} showCursor />
        </div>
      </div>
    </div>
  );
}
