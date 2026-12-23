export default function TerminalWindow({
  title = 'Panel',
  badge,
  actions,
  children,
  className = '',
  bodyClassName = '',
  headerBg = 'bg-[#FFE66D]',
}) {
  return (
    <section className={`term-card flex flex-col overflow-hidden ${className}`}>
      <header
        className={`flex flex-wrap items-center justify-between gap-2 border-b-[2.5px] border-[#111111] px-5 py-3 ${headerBg}`}
      >
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="flex items-center gap-1.5 shrink-0" aria-hidden="true">
            <span className="h-3 w-3 rounded-full border-2 border-[#111111] bg-[#FF6B6B]" />
            <span className="h-3 w-3 rounded-full border-2 border-[#111111] bg-white" />
            <span className="h-3 w-3 rounded-full border-2 border-[#111111] bg-[#4ECDC4]" />
          </div>
          <h2 className="truncate text-xs font-bold uppercase tracking-[0.12em] text-[#111111]">
            {title}
          </h2>
          {badge && <div className="shrink-0">{badge}</div>}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </header>
      <div className={`flex-1 bg-white p-5 ${bodyClassName}`}>{children}</div>
    </section>
  );
}
