import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileUp, Play, Trash2 } from 'lucide-react';
import TerminalWindow from '../components/TerminalWindow';
import { useApp } from '../context/AppContext';
import { createIncident, uploadLogFile } from '../services/api';

export default function ReportIncident() {
  const navigate = useNavigate();
  const fileInputRef = useRef(null);
  const { showToast, setActiveWorkflowStep } = useApp();

  useEffect(() => {
    setActiveWorkflowStep(1);
    return () => setActiveWorkflowStep(null);
  }, [setActiveWorkflowStep]);

  const [form, setForm] = useState({
    uploaded_log: '',
    log_filename: '',
    stored_log_filename: '',
  });
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [uploadedName, setUploadedName] = useState('');
  const [error, setError] = useState('');

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setUploading(true);
    try {
      const res = await uploadLogFile(file);
      setUploadedName(`${res.filename} (${res.line_count} lines)`);
      setForm({
        uploaded_log: res.content,
        log_filename: res.filename,
        stored_log_filename: res.stored_filename,
      });
      showToast(`Uploaded ${res.filename}`, 'success');
    } catch (err) {
      const msg = err.response?.data?.detail || 'Failed to upload log file.';
      setError(msg);
      showToast(msg, 'error');
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const hasFile = Boolean(form.stored_log_filename);
    const hasText = Boolean(form.uploaded_log.trim());
    if (!hasFile && !hasText) {
      setError('Please upload a log file or paste logs before starting the investigation.');
      return;
    }

    const trimmed = form.uploaded_log.trim();
    const inferredFilename =
      form.log_filename ||
      (trimmed.startsWith('{') || trimmed.startsWith('[')
        ? 'pasted_logs.json'
        : trimmed.includes(',') && trimmed.split('\n')[0].toLowerCase().includes('timestamp')
          ? 'pasted_logs.csv'
          : 'pasted_logs.log');

    setSubmitting(true);
    try {
      const incident = await createIncident({
        title: form.log_filename || 'Uploaded Log Investigation',
        service: 'Auto-Detected',
        environment: 'Production',
        priority: 'Medium',
        description: '',
        uploaded_log: form.uploaded_log,
        log_filename: inferredFilename,
        stored_log_filename: form.stored_log_filename || null,
      });

      navigate(`/investigate/${incident.id}`);
    } catch (err) {
      const msg = err.response?.data?.detail || 'Failed to create investigation.';
      setError(msg);
      showToast(msg, 'error');
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl">
      <TerminalWindow title="New Investigation" headerBg="bg-[#FF6B6B]">
        <form onSubmit={handleSubmit} className="space-y-5">
          {error && (
            <div className="rounded-xl border-[2.5px] border-[#111111] bg-[#FFD6D6] px-4 py-3 text-xs font-bold text-[#111111] shadow-brutal-sm">
              {error}
            </div>
          )}

          <div className="space-y-4">
            <div>
              <span className="term-label">Upload Log File</span>
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border-[2.5px] border-dashed border-[#111111] bg-[#FFF8EE] px-4 py-5">
                <div className="flex items-center gap-3 text-sm font-medium text-[#111111]">
                  <span className="flex h-10 w-10 items-center justify-center rounded-lg border-2 border-[#111111] bg-[#FFE66D] shadow-brutal-sm">
                    <FileUp className="h-5 w-5 text-[#111111]" />
                  </span>
                  <span className="font-mono text-xs">
                    {uploadedName || '.csv, .json, .log, .txt'}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".csv,.json,.log,.txt"
                    onChange={handleFileUpload}
                    className="hidden"
                  />
                  <button
                    type="button"
                    disabled={uploading}
                    onClick={() => fileInputRef.current?.click()}
                    className="term-btn-secondary py-2"
                  >
                    {uploading ? 'Uploading...' : 'Choose File'}
                  </button>
                  {uploadedName && (
                    <button
                      type="button"
                      onClick={() => {
                        setUploadedName('');
                        setForm({
                          uploaded_log: '',
                          log_filename: '',
                          stored_log_filename: '',
                        });
                      }}
                      className="term-btn-critical px-2.5 py-2"
                      aria-label="Clear file"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            </div>

            <div>
              <label htmlFor="raw_logs" className="term-label">
                Or Paste Logs
              </label>
              <textarea
                id="raw_logs"
                rows={9}
                value={form.uploaded_log}
                onChange={(e) =>
                  setForm((prev) => ({
                    ...prev,
                    uploaded_log: e.target.value,
                    stored_log_filename: '',
                  }))
                }
                placeholder="Paste raw .log, .txt, CSV, or JSON logs here..."
                className="term-input font-mono text-xs leading-relaxed resize-y"
              />
            </div>
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={submitting}
              className="term-btn w-full py-3.5 text-sm tracking-wider shadow-brutal"
            >
              <Play className="h-4 w-4" />
              {submitting ? 'Starting...' : 'Start Investigation'}
            </button>
          </div>
        </form>
      </TerminalWindow>
    </div>
  );
}
