import { jsPDF } from 'jspdf';

/**
 * Format ISO timestamp into compact IST (Asia/Kolkata) string.
 */
export function formatTimestamp(isoString) {
  if (!isoString) return 'N/A';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return String(isoString);
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(date);
  const get = (type) => parts.find((p) => p.type === type)?.value || '';
  return `${get('year')}-${get('month')}-${get('day')} ${get('hour')}:${get('minute')}:${get('second')} IST`;
}

export function formatShortDate(isoString) {
  if (!isoString) return 'N/A';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return String(isoString);
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(date);
}

/**
 * Neo-Brutalist color tokens for severity, priority, or status badges.
 */
export function getToneClasses(value = '') {
  const key = String(value).toLowerCase();
  if (['critical', 'error', 'offline', 'err'].includes(key)) {
    return {
      text: 'text-[#111111]',
      border: 'border-[#111111]',
      bg: 'bg-[#FF6B6B]',
      dot: 'bg-[#111111]',
      hex: '#FF6B6B',
    };
  }
  if (['warning', 'warn', 'wrn', 'high', 'medium', 'pending', 'mock_ready', 'fallback_memory'].includes(key)) {
    return {
      text: 'text-[#111111]',
      border: 'border-[#111111]',
      bg: 'bg-[#FFE66D]',
      dot: 'bg-[#111111]',
      hex: '#FFE66D',
    };
  }
  if (['info', 'inf', 'investigating', 'low', 'in_progress'].includes(key)) {
    return {
      text: 'text-[#111111]',
      border: 'border-[#111111]',
      bg: 'bg-[#A78BFA]',
      dot: 'bg-[#111111]',
      hex: '#A78BFA',
    };
  }
  return {
    text: 'text-[#111111]',
    border: 'border-[#111111]',
    bg: 'bg-[#4ECDC4]',
    dot: 'bg-[#111111]',
    hex: '#4ECDC4',
  };
}

/**
 * Trigger browser download of a JSON report file.
 */
export function downloadReportJSON(report) {
  if (!report) return;
  const filename = `${report.incident_code || report.id || 'incident-report'}.json`;
  const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

/**
 * Generate and download a crisp PDF report using jsPDF.
 */
export function downloadReportPDF(report) {
  if (!report) return;
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  const margin = 42;
  const pageWidth = doc.internal.pageSize.getWidth() - margin * 2;
  let y = 48;

  const ensureSpace = (needed = 24) => {
    if (y + needed > doc.internal.pageSize.getHeight() - 48) {
      doc.addPage();
      y = 48;
    }
  };

  doc.setFillColor(255, 230, 109);
  doc.rect(0, 0, doc.internal.pageSize.getWidth(), 82, 'F');
  doc.setDrawColor(17, 17, 17);
  doc.setLineWidth(2);
  doc.line(0, 82, doc.internal.pageSize.getWidth(), 82);
  doc.setTextColor(17, 17, 17);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(15);
  doc.text('AI INCIDENT INTELLIGENCE PLATFORM', margin, 36);
  doc.setFontSize(9);
  doc.setFont('courier', 'normal');
  doc.text(
    `REPORT: ${report.incident_code || report.id}  |  SOURCE: ${(report.ai_source || 'local').toUpperCase()}  |  GENERATED: ${formatTimestamp(report.created_at)}`,
    margin,
    58,
  );

  y = 110;
  doc.setTextColor(17, 17, 17);
  doc.setFontSize(11);
  doc.setFont('helvetica', 'bold');
  doc.text(`Incident: ${report.incident_title || report.incident_id}`, margin, y);
  y += 20;

  doc.setFont('courier', 'normal');
  doc.setFontSize(9.5);
  const metaLines = [
    `Classification : ${report.classification}`,
    `Severity       : ${report.severity}`,
    `Confidence     : ${Number(report.confidence).toFixed(1)}%`,
    `Service        : ${report.service || 'N/A'} (${report.environment || 'N/A'})`,
    `Status         : ${report.status || 'Completed'}`,
  ];
  metaLines.forEach((line) => {
    ensureSpace(16);
    doc.text(line, margin, y);
    y += 15;
  });

  y += 10;
  doc.setFont('helvetica', 'bold');
  doc.text('ROOT CAUSE ANALYSIS', margin, y);
  y += 14;
  doc.setFont('courier', 'normal');
  const rcLines = doc.splitTextToSize(report.root_cause || 'N/A', pageWidth);
  rcLines.forEach((line) => {
    ensureSpace(14);
    doc.text(line, margin, y);
    y += 13;
  });

  y += 10;
  doc.setFont('helvetica', 'bold');
  doc.text('EVIDENCE LIST', margin, y);
  y += 14;
  doc.setFont('courier', 'normal');
  (report.evidence || []).forEach((item, idx) => {
    const text =
      typeof item === 'string'
        ? `[${idx + 1}] ${item}`
        : `[${item.id || idx + 1}] (${item.source || 'log'}) ${item.snippet || ''}`;
    const wrapped = doc.splitTextToSize(text, pageWidth);
    wrapped.forEach((line) => {
      ensureSpace(14);
      doc.text(line, margin, y);
      y += 13;
    });
  });

  y += 10;
  doc.setFont('helvetica', 'bold');
  doc.text('CAUSAL CHAIN', margin, y);
  y += 14;
  doc.setFont('courier', 'normal');
  (report.causal_chain || []).forEach((node, idx) => {
    const text =
      typeof node === 'string'
        ? `${idx + 1}. ${node}`
        : `${node.step || idx + 1}. ${node.node}: ${node.detail} [${node.impact || 'INFO'}]`;
    const wrapped = doc.splitTextToSize(text, pageWidth);
    wrapped.forEach((line) => {
      ensureSpace(14);
      doc.text(line, margin, y);
      y += 13;
    });
  });

  if (report.report_text) {
    y += 10;
    doc.setFont('helvetica', 'bold');
    doc.text('RAW REPORT TRANSCRIPT', margin, y);
    y += 14;
    doc.setFont('courier', 'normal');
    doc.setFontSize(8.5);
    const wrapped = doc.splitTextToSize(report.report_text, pageWidth);
    wrapped.forEach((line) => {
      ensureSpace(12);
      doc.text(line, margin, y);
      y += 11;
    });
  }

  doc.save(`${report.incident_code || report.id || 'incident-report'}.pdf`);
}
