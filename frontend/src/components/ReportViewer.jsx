import { Copy, Check } from 'lucide-react';
import { useState } from 'react';

export default function ReportViewer({ text = '' }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="border border-[#00FF66]/40 bg-[#050505]">
      <div className="flex items-center justify-between border-b border-[#00FF66]/25 bg-[#0a0f0b] px-3 py-1.5 text-[10px] uppercase tracking-widest text-[#9EFFA8]">
        <span>report_transcript.txt</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 border border-[#00FF66]/45 px-2 py-0.5 text-[#00FF66] hover:bg-[#00FF66] hover:text-[#050505]"
        >
          {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
          {copied ? 'COPIED' : 'COPY'}
        </button>
      </div>
      <pre className="max-h-[340px] overflow-auto whitespace-pre-wrap break-words p-4 text-xs leading-relaxed text-[#9EFFA8]">
        {text || 'No human-readable transcript attached.'}
      </pre>
    </div>
  );
}
