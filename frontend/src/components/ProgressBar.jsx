export default function ProgressBar({
  value = 0,
  label,
  sublabel,
  tone = 'primary',
}) {
  const clamped = Math.max(0, Math.min(100, Number(value) || 0));

  const colorMap = {
    primary: 'bg-[#4ECDC4]',
    critical: 'bg-[#FF6B6B]',
    warning: 'bg-[#FFE66D]',
    info: 'bg-[#A78BFA]',
  };

  return (
    <div className="w-full">
      {(label || sublabel) && (
        <div className="mb-2 flex items-center justify-between text-xs font-bold uppercase tracking-wider text-[#111111]">
          <span>{label}</span>
          <span className="font-mono">{sublabel || `${clamped.toFixed(1)}%`}</span>
        </div>
      )}
      <div className="h-5 w-full overflow-hidden rounded-full border-[2.5px] border-[#111111] bg-[#FFF8EE] shadow-brutal-sm">
        <div
          className={`h-full border-r-[2.5px] border-[#111111] transition-all duration-300 ${
            clamped === 0 ? 'border-r-0' : ''
          } ${colorMap[tone] || colorMap.primary}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
