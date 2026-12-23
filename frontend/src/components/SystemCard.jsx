import { getToneClasses } from '../utils/formatters';

export default function SystemCard({
  label,
  value,
  subtext,
  icon: Icon,
  tone = 'primary',
  badge,
}) {
  const toneMap = {
    primary: getToneClasses('online'),
    critical: getToneClasses('critical'),
    warning: getToneClasses('warning'),
    info: getToneClasses('info'),
  };
  const colors = toneMap[tone] || toneMap.primary;

  return (
    <div className={`term-card relative overflow-hidden p-4 border-l-2 ${colors.border}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-[10px] uppercase tracking-[0.18em] text-[#9EFFA8]/80">{label}</p>
          <p className={`mt-1.5 text-2xl font-bold tracking-tight ${colors.text}`}>{value}</p>
          {subtext && (
            <p className="mt-1 truncate text-[11px] text-[#9EFFA8]/70">{subtext}</p>
          )}
        </div>
        {Icon && (
          <div className={`shrink-0 border p-2 ${colors.border} ${colors.bg} ${colors.text}`}>
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
      {badge && <div className="mt-2">{badge}</div>}
    </div>
  );
}
