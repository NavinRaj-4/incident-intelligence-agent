import { getToneClasses } from '../utils/formatters';

export default function StatusIndicator({ label, pulse = false, showDot = true, className = '' }) {
  const tone = getToneClasses(label);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border-2 border-[#111111] px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#111111] shadow-brutal-sm ${tone.bg} ${className}`}
    >
      {showDot && (
        <span className="relative flex h-2 w-2">
          {pulse && (
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#111111] opacity-50" />
          )}
          <span className="relative inline-flex h-2 w-2 rounded-full bg-[#111111]" />
        </span>
      )}
      {label}
    </span>
  );
}
