import { ArrowRight } from 'lucide-react';
import StatusIndicator from './StatusIndicator';

const CARD_COLORS = ['bg-[#FFE66D]', 'bg-[#FFD6D6]', 'bg-[#E9DFFF]', 'bg-[#D6F5F2]'];

export default function CausalChainView({ chain = [] }) {
  if (!chain.length) {
    return (
      <div className="rounded-xl border-2 border-dashed border-[#111111]/40 bg-[#FFF8EE] py-6 text-center text-xs font-medium text-[#555555]">
        No causal chain steps returned by the agent.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3 lg:flex-row lg:items-stretch lg:overflow-x-auto pb-1">
      {chain.map((item, idx) => {
        const isString = typeof item === 'string';
        const step = isString ? idx + 1 : item.step || idx + 1;
        const node = isString ? `Stage ${idx + 1}` : item.node || `Stage ${idx + 1}`;
        const detail = isString ? item : item.detail || '';
        const impact = isString ? null : item.impact || null;
        const bg = CARD_COLORS[idx % CARD_COLORS.length];

        return (
          <div key={idx} className="flex items-center gap-2.5 lg:flex-1 lg:min-w-[190px]">
            <div
              className={`flex-1 rounded-xl border-[2.5px] border-[#111111] p-3.5 shadow-brutal-sm h-full ${bg}`}
            >
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="inline-flex items-center rounded-full border-2 border-[#111111] bg-white px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#111111]">
                  Step {step}
                </span>
                {impact && <StatusIndicator label={impact} showDot={false} />}
              </div>
              {!isString && (
                <p className="text-xs font-bold uppercase tracking-wide text-[#111111]">
                  {node}
                </p>
              )}
              <p className="mt-1 text-xs font-medium leading-relaxed text-[#111111]">
                {detail}
              </p>
            </div>
            {idx < chain.length - 1 && (
              <ArrowRight className="hidden h-5 w-5 shrink-0 stroke-[2.5] text-[#111111] lg:block" />
            )}
          </div>
        );
      })}
    </div>
  );
}
