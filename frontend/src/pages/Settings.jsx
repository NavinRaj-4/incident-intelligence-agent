import { useEffect, useState } from 'react';
import { Monitor, Save, Sliders } from 'lucide-react';
import TerminalWindow from '../components/TerminalWindow';
import { useApp } from '../context/AppContext';
import { fetchAIConfig, getApiBaseUrl, updateAIConfig } from '../services/api';

function ToggleRow({ label, description, checked, onChange }) {
  return (
    <div className="flex items-center justify-between gap-4 rounded-xl border-2 border-[#111111] bg-[#FFF8EE] p-4 shadow-brutal-sm">
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-[#111111]">{label}</p>
        <p className="mt-0.5 text-xs text-[#444444]">{description}</p>
      </div>
      {/* Neo-Brutalist pill switch inspired directly by reference image */}
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={`relative flex h-8 w-14 shrink-0 items-center rounded-full border-[2.5px] border-[#111111] p-1 transition-colors shadow-brutal-sm ${
          checked ? 'bg-[#4ECDC4]' : 'bg-white'
        }`}
      >
        <span
          className={`h-5 w-5 rounded-full border-2 border-[#111111] bg-white transition-transform ${
            checked ? 'translate-x-6' : 'translate-x-0'
          }`}
        />
      </button>
    </div>
  );
}

export default function Settings() {
  const {
    crtEnabled,
    setCrtEnabled,
    setActiveWorkflowStep,
    showToast,
  } = useApp();

  const [aiConfig, setAiConfig] = useState({
    ai_agent_url: '',
    enable_mock_fallback: false,
    timeout_seconds: 15,
    mode: 'langgraph-local',
    entrypoint: 'src/agent/graph.py::run_incident_agent',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setActiveWorkflowStep(null);
    fetchAIConfig()
      .then((data) => setAiConfig(data))
      .catch(() => {
        showToast('Unable to load backend config.', 'error');
      });
  }, [setActiveWorkflowStep, showToast]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await updateAIConfig({
        ai_agent_url: aiConfig.ai_agent_url || 'http://localhost:8001/analyze',
        enable_mock_fallback: Boolean(aiConfig.enable_mock_fallback),
        timeout_seconds: Number(aiConfig.timeout_seconds) || 15,
      });
      showToast('Configuration saved.', 'success');
    } catch {
      showToast('Failed to save configuration.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <TerminalWindow
        title="Display"
        headerBg="bg-[#FFE66D]"
        badge={<Monitor className="h-4 w-4 text-[#111111]" />}
      >
        <div className="space-y-3">
          <ToggleRow
            label="Dot Grid Background"
            description="Show the Neo Brutalism subtle dot pattern across the cream canvas."
            checked={crtEnabled}
            onChange={setCrtEnabled}
          />
        </div>
      </TerminalWindow>

      <TerminalWindow
        title="Agent & API Info"
        headerBg="bg-[#4ECDC4]"
        badge={<Sliders className="h-4 w-4 text-[#111111]" />}
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div className="rounded-xl border-2 border-[#111111] bg-[#FFF8EE] p-3.5 text-xs space-y-1">
            <p className="font-bold text-[#111111]">
              Backend API: <span className="font-mono font-medium">{getApiBaseUrl()}</span>
            </p>
            <p className="font-bold text-[#111111]">
              Active Agent: <span className="font-mono font-medium">{aiConfig.entrypoint || 'src/agent/graph.py::run_incident_agent'}</span>
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-12">
            <div className="sm:col-span-8">
              <label htmlFor="ai_url" className="term-label">
                Fallback / External URL (Unused when local agent is active)
              </label>
              <input
                id="ai_url"
                type="url"
                required
                value={aiConfig.ai_agent_url}
                onChange={(e) => setAiConfig((p) => ({ ...p, ai_agent_url: e.target.value }))}
                placeholder="http://localhost:8001/analyze"
                className="term-input"
              />
            </div>

            <div className="sm:col-span-4">
              <label htmlFor="ai_timeout" className="term-label">
                Timeout (sec)
              </label>
              <input
                id="ai_timeout"
                type="number"
                min={2}
                max={120}
                value={aiConfig.timeout_seconds}
                onChange={(e) => setAiConfig((p) => ({ ...p, timeout_seconds: e.target.value }))}
                className="term-input"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button type="submit" disabled={saving} className="term-btn">
              <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Settings'}
            </button>
          </div>
        </form>
      </TerminalWindow>
    </div>
  );
}
