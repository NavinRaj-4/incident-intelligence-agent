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
 * Clean legacy double-colon formatting artifacts before rendering PDFs.
 */
function sanitizePdfText(text = '') {
  return String(text ?? '')
    .replace(/INCIDENT REPORT\s*::\s*/g, 'INCIDENT REPORT - ')
    .replace(/graph\.py\s*::\s*run_incident_agent/g, 'graph.py (run_incident_agent)')
    .replace(/:\s*:/g, ' - ')
    .replace(/\[\s*([A-Za-z0-9_.:/-]+)\s*\)/g, '[$1]')
    .replace(/\u2192/g, '->')
    .replace(/\u2014/g, '-')
    .replace(/\u2013/g, '-');
}

/**
 * Ensure printable ASCII spacing inside courier PDF evidence without clipping brackets.
 */
function drawWrappedLines(doc, text, x, y, maxWidth, lineHeight, ensureSpace) {
  const safe = sanitizePdfText(text);
  const lines = doc.splitTextToSize(safe, maxWidth);
  lines.forEach((line) => {
    ensureSpace(lineHeight + 4);
    doc.text(line, x, y);
    y += lineHeight;
  });
  return y;
}

/**
 * Neo-Brutalist color tokens for severity, priority, or status badges.
 */
export function getToneClasses(value = '') {
  const key = String(value).toLowerCase();
  if (['critical', 'error', 'offline', 'err', 'immediate', 'rejected'].includes(key)) {
    return {
      text: 'text-[#111111]',
      border: 'border-[#111111]',
      bg: 'bg-[#FF6B6B]',
      dot: 'bg-[#111111]',
      hex: '#FF6B6B',
    };
  }
  if (['warning', 'warn', 'wrn', 'high', 'medium', 'pending', 'pending_human_approval', 'more_investigation', 'mock_ready', 'fallback_memory'].includes(key)) {
    return {
      text: 'text-[#111111]',
      border: 'border-[#111111]',
      bg: 'bg-[#FFE66D]',
      dot: 'bg-[#111111]',
      hex: '#FFE66D',
    };
  }
  if (['info', 'inf', 'investigating', 'low', 'in_progress', 'read_only_recommendation_only'].includes(key)) {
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
 * Shared PDF layout helper (Neo-Brutalist yellow header + crisp margins).
 */
function createStyledPdf(title, subtitle) {
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  const margin = 42;
  const pageWidth = doc.internal.pageSize.getWidth() - margin * 2;
  const pageHeight = doc.internal.pageSize.getHeight();
  let y = 108;

  doc.setFillColor(255, 230, 109);
  doc.rect(0, 0, doc.internal.pageSize.getWidth(), 82, 'F');
  doc.setDrawColor(17, 17, 17);
  doc.setLineWidth(2);
  doc.line(0, 82, doc.internal.pageSize.getWidth(), 82);
  doc.setTextColor(17, 17, 17);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(15);
  doc.text(sanitizePdfText(title), margin, 36);
  doc.setFontSize(9);
  doc.setFont('courier', 'normal');
  doc.text(sanitizePdfText(subtitle), margin, 58);

  const ensureSpace = (needed = 24) => {
    if (y + needed > pageHeight - 46) {
      doc.addPage();
      y = 48;
    }
  };

  const sectionHeading = (label) => {
    y += 10;
    ensureSpace(28);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(10.5);
    doc.setTextColor(17, 17, 17);
    doc.text(sanitizePdfText(label), margin, y);
    y += 5;
    doc.setDrawColor(17, 17, 17);
    doc.setLineWidth(1);
    doc.line(margin, y, margin + pageWidth, y);
    y += 13;
  };

  const metaRow = (label, value) => {
    ensureSpace(16);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(9.5);
    doc.text(`${label}`, margin, y);
    doc.setFont('courier', 'normal');
    doc.setFontSize(9.5);
    const wrapped = doc.splitTextToSize(sanitizePdfText(value || 'N/A'), pageWidth - 115);
    wrapped.forEach((line, idx) => {
      if (idx > 0) {
        y += 13;
        ensureSpace(14);
      }
      doc.text(line, margin + 115, y);
    });
    y += 15;
  };

  return {
    doc,
    margin,
    pageWidth,
    getY: () => y,
    setY: (nextY) => {
      y = nextY;
    },
    ensureSpace,
    sectionHeading,
    metaRow,
  };
}

/**
 * Generate and download a clean Incident Report PDF using jsPDF.
 */
export function downloadReportPDF(report) {
  if (!report) return;
  const pdf = createStyledPdf(
    'AI INCIDENT INTELLIGENCE PLATFORM',
    `REPORT: ${report.incident_code || report.id}  |  SOURCE: ${(report.ai_source || 'local').toUpperCase()}  |  GENERATED: ${formatTimestamp(report.created_at)}`,
  );
  const { doc, margin, pageWidth, ensureSpace, sectionHeading, metaRow } = pdf;

  metaRow('Incident', report.incident_title || report.incident_id);
  metaRow('Classification', report.classification);
  metaRow('Severity', report.severity);
  metaRow('Confidence', `${Number(report.confidence || 0).toFixed(1)}%`);
  metaRow('Service', `${report.service || 'N/A'} (${report.environment || 'N/A'})`);
  metaRow('Status', report.status || 'Completed');

  sectionHeading('ROOT CAUSE ANALYSIS');
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9.5);
  pdf.setY(drawWrappedLines(doc, report.root_cause || 'N/A', margin, pdf.getY(), pageWidth, 13, ensureSpace));

  sectionHeading('EVIDENCE LIST');
  (report.evidence || []).forEach((item, idx) => {
    ensureSpace(30);
    if (typeof item === 'string') {
      doc.setFont('courier', 'normal');
      doc.setFontSize(8.5);
      pdf.setY(drawWrappedLines(doc, `${idx + 1}. ${item}`, margin, pdf.getY(), pageWidth, 12, ensureSpace));
    } else {
      const header = `${item.id || `EV-${idx + 1}`}  |  Source: ${item.source || 'log'}${item.timestamp ? `  |  ${item.timestamp}` : ''}`;
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8.5);
      pdf.setY(drawWrappedLines(doc, header, margin, pdf.getY(), pageWidth, 12, ensureSpace));
      doc.setFont('courier', 'normal');
      doc.setFontSize(8);
      pdf.setY(drawWrappedLines(doc, item.snippet || '', margin + 8, pdf.getY(), pageWidth - 8, 11, ensureSpace));
    }
    pdf.setY(pdf.getY() + 6);
  });

  sectionHeading('CAUSAL CHAIN');
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9);
  (report.causal_chain || []).forEach((node, idx) => {
    const text =
      typeof node === 'string'
        ? `${idx + 1}. ${node}`
        : `${node.step || idx + 1}. ${node.node}: ${node.detail}`;
    pdf.setY(drawWrappedLines(doc, text, margin, pdf.getY(), pageWidth, 13, ensureSpace));
    pdf.setY(pdf.getY() + 3);
  });

  if (report.report_text) {
    sectionHeading('SUMMARY TRANSCRIPT');
    doc.setFont('courier', 'normal');
    doc.setFontSize(8.5);
    pdf.setY(drawWrappedLines(doc, report.report_text, margin, pdf.getY(), pageWidth, 11.5, ensureSpace));
  }

  doc.save(`${report.incident_code || report.id || 'incident-report'}.pdf`);
}

/**
 * Generate and download a complete Recommendations & Approval Package PDF.
 */
export function downloadRecommendationPDF(rec) {
  if (!rec) return;
  const pkg = rec.approval_package || {};
  const approvalStatus = pkg.approval_status || String(rec.decision || 'pending').toUpperCase();
  const executionMode = pkg.execution_mode || 'READ_ONLY_RECOMMENDATION_ONLY';

  const pdf = createStyledPdf(
    'RECOMMENDATIONS & APPROVAL PACKAGE',
    `REPORT: ${rec.incident_code || rec.report_id}  |  STATUS: ${approvalStatus}  |  GENERATED: ${formatTimestamp(rec.updated_at || rec.created_at)}`,
  );
  const { doc, margin, pageWidth, ensureSpace, sectionHeading, metaRow } = pdf;

  metaRow('Uploaded File', rec.log_filename || rec.incident_title || rec.report_id);
  metaRow('Classification', rec.classification);
  metaRow('Severity', rec.severity);
  metaRow('Confidence', `${Number(rec.confidence || 0).toFixed(1)}%`);
  metaRow('Approval Status', approvalStatus);
  metaRow('Execution Mode', executionMode);
  if (rec.decision_note) {
    metaRow('Reviewer Note', rec.decision_note);
  }

  sectionHeading('ROOT CAUSE SUMMARY');
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9.5);
  pdf.setY(drawWrappedLines(doc, rec.root_cause || 'N/A', margin, pdf.getY(), pageWidth, 13, ensureSpace));

  sectionHeading('RECOMMENDATIONS & PROPOSED SOLUTIONS');
  const items = rec.recommendations || [];
  if (items.length === 0) {
    doc.setFont('helvetica', 'italic');
    doc.setFontSize(9);
    pdf.setY(drawWrappedLines(doc, 'No recommendations generated yet.', margin, pdf.getY(), pageWidth, 13, ensureSpace));
  } else {
    items.forEach((item, idx) => {
      ensureSpace(28);
      if (typeof item === 'string') {
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(9.5);
        pdf.setY(drawWrappedLines(doc, `${idx + 1}. ${item}`, margin, pdf.getY(), pageWidth, 13, ensureSpace));
      } else {
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(10);
        pdf.setY(drawWrappedLines(doc, `${idx + 1}. ${item.title || 'Recommended Remediation'}`, margin, pdf.getY(), pageWidth, 13, ensureSpace));
        if (item.description) {
          doc.setFont('helvetica', 'italic');
          doc.setFontSize(8.5);
          pdf.setY(drawWrappedLines(doc, item.description, margin + 8, pdf.getY(), pageWidth - 8, 12, ensureSpace));
        }
        (item.steps || []).forEach((step, sIdx) => {
          doc.setFont('courier', 'normal');
          doc.setFontSize(8.5);
          pdf.setY(drawWrappedLines(doc, `${sIdx + 1}) ${step}`, margin + 12, pdf.getY(), pageWidth - 12, 12, ensureSpace));
        });
      }
      pdf.setY(pdf.getY() + 6);
    });
  }

  const riskImpact = pkg.risk_and_impact;
  if (riskImpact) {
    sectionHeading('RISK & IMPACT ANALYSIS');
    if (riskImpact.user_impact_summary) {
      metaRow('User Impact', riskImpact.user_impact_summary);
    }
    if ((riskImpact.affected_services || []).length > 0) {
      metaRow('Affected Services', riskImpact.affected_services.join(', '));
    }
    if ((riskImpact.downstream_dependencies || []).length > 0) {
      metaRow('Dependencies', riskImpact.downstream_dependencies.join(', '));
    }
    (riskImpact.risks || []).forEach((risk, idx) => {
      ensureSpace(24);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9);
      pdf.setY(drawWrappedLines(doc, `- [${String(risk.severity || 'medium').toUpperCase()}] ${risk.risk_description}`, margin, pdf.getY(), pageWidth, 12, ensureSpace));
      if (risk.mitigation_hint) {
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(8.5);
        pdf.setY(drawWrappedLines(doc, `Mitigation: ${risk.mitigation_hint}`, margin + 10, pdf.getY(), pageWidth - 10, 11.5, ensureSpace));
      }
      pdf.setY(pdf.getY() + 4);
    });
  }

  const vr = pkg.validation_and_rollback;
  if (vr) {
    sectionHeading('VALIDATION PLAN');
    doc.setFont('courier', 'normal');
    doc.setFontSize(8.5);
    (vr.validation_steps || []).forEach((step, idx) => {
      pdf.setY(drawWrappedLines(doc, `${idx + 1}. ${step}`, margin, pdf.getY(), pageWidth, 12, ensureSpace));
    });
    if (vr.success_criteria) {
      pdf.setY(pdf.getY() + 4);
      metaRow('Success Criteria', vr.success_criteria);
    }

    sectionHeading('ROLLBACK PLAN');
    doc.setFont('courier', 'normal');
    doc.setFontSize(8.5);
    (vr.rollback_steps || []).forEach((step, idx) => {
      pdf.setY(drawWrappedLines(doc, `${idx + 1}. ${step}`, margin, pdf.getY(), pageWidth, 12, ensureSpace));
    });
    if (vr.rollback_triggers) {
      pdf.setY(pdf.getY() + 4);
      metaRow('Rollback Triggers', vr.rollback_triggers);
    }
  }

  if ((rec.decision_history || []).length > 0) {
    sectionHeading('DECISION HISTORY');
    doc.setFont('courier', 'normal');
    doc.setFontSize(8.5);
    rec.decision_history.forEach((entry) => {
      const line = `${formatTimestamp(entry.decided_at)}  |  ${entry.decision.replace(/_/g, ' ').toUpperCase()}${entry.note ? `  |  ${entry.note}` : ''}`;
      pdf.setY(drawWrappedLines(doc, line, margin, pdf.getY(), pageWidth, 12, ensureSpace));
    });
  }

  doc.save(`${rec.incident_code || rec.report_id || 'recommendations'}-solutions.pdf`);
}
