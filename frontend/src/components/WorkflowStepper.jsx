import { useLocation } from 'react-router-dom';
import { useApp } from '../context/AppContext';

const STEPS = [
  { step: 1, title: 'Report Incident', activeColor: 'bg-[#FF6B6B]' },
  { step: 2, title: 'Investigation', activeColor: 'bg-[#FFE66D]' },
  { step: 3, title: 'Diagnosis', activeColor: 'bg-[#A78BFA]' },
  { step: 4, title: 'Report', activeColor: 'bg-[#4ECDC4]' },
];

export default function WorkflowStepper() {
  const { pathname } = useLocation();
  const { activeWorkflowStep } = useApp();

  let currentStep = 0;
  if (activeWorkflowStep) {
    currentStep = activeWorkflowStep;
  } else if (pathname.startsWith('/new-investigation')) {
    currentStep = 1;
  } else if (pathname.startsWith('/investigate/')) {
    currentStep = 2;
  } else if (pathname.startsWith('/reports/')) {
    currentStep = 4;
  }

  return (
    <div className="mb-7 overflow-x-auto pb-1 no-print" aria-label="Investigation workflow">
      {/* Joined Neo-Brutalist Tab Bar inspired by reference */}
      <div className="mx-auto flex min-w-[540px] max-w-4xl overflow-hidden rounded-xl border-[2.5px] border-[#111111] bg-white shadow-brutal">
        {STEPS.map(({ step, title, activeColor }, idx) => {
          const isCurrent = step === currentStep;
          const isDone = currentStep > 0 && step < currentStep;

          return (
            <div
              key={step}
              className={`flex flex-1 items-center justify-center gap-2 px-3 py-2.5 text-xs font-bold uppercase tracking-wider transition-colors ${
                idx < STEPS.length - 1 ? 'border-r-[2.5px] border-[#111111]' : ''
              } ${
                isCurrent
                  ? `${activeColor} text-[#111111]`
                  : isDone
                    ? 'bg-[#E6FAF8] text-[#111111]'
                    : 'bg-white text-[#555555]'
              }`}
            >
              <span
                className={`inline-flex h-5 w-5 items-center justify-center rounded-full border-2 border-[#111111] text-[10px] font-bold ${
                  isCurrent ? 'bg-white' : isDone ? 'bg-[#4ECDC4]' : 'bg-[#FFF8EE]'
                }`}
              >
                {step}
              </span>
              <span className="truncate">{title}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
