import { useEffect, useState } from 'react';

interface HealthStatus {
  status: string;
  checkpoint_present: boolean;
  checkpoint_is_untrained_placeholder: boolean;
}

interface TopEntity {
  name: string;
  importance_score: number;
}

interface PredictReport {
  patient_id: string;
  predicted_risk: number;
  risk_level: string;
  top_entities: TopEntity[];
  summary: string;
  _checkpoint_is_untrained_placeholder?: boolean;
  [key: string]: unknown;
}

interface PredictionRow {
  id: number;
  patient_id: string;
  predicted_risk: number;
  risk_level: string;
  created_at: string;
}

type Tab = 'predict' | 'history';

function RiskBadge({ level }: { level: string | undefined }) {
  const cls =
    (level || '').toUpperCase() === 'HIGH'
      ? 'bg-red-100 text-red-700 border border-red-300'
      : 'bg-green-100 text-green-700 border border-green-300';
  return (
    <span className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ${cls}`}>
      {level}
    </span>
  );
}

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [healthError, setHealthError] = useState('');

  const [tab, setTab] = useState<Tab>('predict');

  const [patientId, setPatientId] = useState('');
  const [noteText, setNoteText] = useState('');
  const [file, setFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [report, setReport] = useState<PredictReport | null>(null);
  const [showRaw, setShowRaw] = useState(false);

  const [history, setHistory] = useState<PredictionRow[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');

  useEffect(() => {
    fetch('/health')
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealthError('Could not reach backend /health.'));
  }, []);

  const loadHistory = async () => {
    setHistoryLoading(true);
    setHistoryError('');
    try {
      const r = await fetch('/predictions');
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      setHistory(await r.json());
    } catch {
      setHistoryError('Could not load prediction history (is MySQL configured?).');
    } finally {
      setHistoryLoading(false);
    }
  };

  const switchTab = (t: Tab) => {
    setTab(t);
    if (t === 'history' && history.length === 0) loadHistory();
  };

  const runCharta = async () => {
    setError('');
    setReport(null);

    if (!file && !noteText.trim()) {
      setError('Paste a clinical note or choose a .txt file first.');
      return;
    }

    setLoading(true);
    try {
      let res: Response;
      if (file) {
        const form = new FormData();
        form.append('file', file);
        if (patientId.trim()) form.append('patient_id', patientId.trim());
        res = await fetch('/predict/upload', { method: 'POST', body: form });
      } else {
        res = await fetch('/predict', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: noteText, patient_id: patientId.trim() || null }),
        });
      }
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setReport(data);
      if (tab === 'history') loadHistory();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Request failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 font-sans text-gray-900">
      <h1 className="text-3xl font-bold mb-2">CHARTA</h1>
      <p className="text-gray-500 mb-4">
        Paste a clinical note, or upload a .txt file, to run it through Layers 1–5 and get a
        readmission-risk report.
      </p>

      {health && health.checkpoint_present && !health.checkpoint_is_untrained_placeholder && (
        <div className="bg-green-50 border border-green-300 text-green-800 text-sm rounded-md px-3 py-2 mb-4">
          backend ready — real checkpoint loaded.
        </div>
      )}
      {health && health.checkpoint_present && health.checkpoint_is_untrained_placeholder && (
        <div className="bg-yellow-50 border border-yellow-300 text-yellow-800 text-sm rounded-md px-3 py-2 mb-4">
          backend ready, but the loaded checkpoint is an <strong>UNTRAINED PLACEHOLDER</strong>{' '}
          (random weights). Scores will be meaningless until you supply the real trained
          checkpoint.
        </div>
      )}
      {health && !health.checkpoint_present && (
        <div className="bg-red-50 border border-red-300 text-red-800 text-sm rounded-md px-3 py-2 mb-4">
          backend up, but no checkpoint at <code>models/best_readmission_model.pt</code> —
          predictions will fail (see DEPLOYMENT.md).
        </div>
      )}
      {healthError && (
        <div className="bg-red-50 border border-red-300 text-red-800 text-sm rounded-md px-3 py-2 mb-4">
          {healthError}
        </div>
      )}

      <div className="flex gap-2 border-b border-gray-200 mb-6">
        <button
          className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px ${
            tab === 'predict'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
          onClick={() => switchTab('predict')}
        >
          Run a note
        </button>
        <button
          className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px ${
            tab === 'history'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
          onClick={() => switchTab('history')}
        >
          History
        </button>
      </div>

      {tab === 'predict' && (
        <div>
          <label className="block text-sm font-medium mb-1">Patient ID (optional)</label>
          <input
            className="w-full border border-gray-300 rounded-md px-3 py-2 mb-4 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            value={patientId}
            onChange={(e) => setPatientId(e.target.value)}
            placeholder="auto-generated if left blank"
          />

          <label className="block text-sm font-medium mb-1">Clinical note</label>
          <textarea
            className="w-full border border-gray-300 rounded-md px-3 py-2 mb-4 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
            rows={8}
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            placeholder="Patient has hypertension and takes lisinopril... or upload a .txt file below"
          />

          <label className="block text-sm font-medium mb-1">…or upload a .txt file</label>
          <input
            type="file"
            accept=".txt"
            className="block w-full text-sm mb-4"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />

          <button
            className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-medium px-4 py-2 rounded-md text-sm"
            onClick={runCharta}
            disabled={loading}
          >
            {loading && (
              <span className="h-4 w-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
            )}
            Run CHARTA
          </button>

          {error && (
            <div className="bg-red-50 border border-red-300 text-red-800 text-sm rounded-md px-3 py-2 mt-4">
              {error}
            </div>
          )}

          {report && (
            <div className="mt-8">
              {report._checkpoint_is_untrained_placeholder && (
                <div className="bg-yellow-50 border border-yellow-300 text-yellow-800 text-sm rounded-md px-3 py-2 mb-4">
                  This checkpoint is an untrained placeholder (random weights) — the score
                  below is not a real prediction.
                </div>
              )}

              <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
                Readmission risk
              </h2>
              <div className="flex items-center gap-3 mb-6">
                <RiskBadge level={report.risk_level} />
                <span className="text-lg font-mono">{report.predicted_risk.toFixed(3)}</span>
              </div>

              <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
                Top contributing entities
              </h2>
              <div className="space-y-2 mb-6">
                {report.top_entities.map((e, i) => {
                  const max = report.top_entities[0]?.importance_score || 1;
                  return (
                    <div key={i}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="font-medium">{e.name}</span>
                        <span className="font-mono text-gray-500">{(e.importance_score ?? 0).toFixed(3)}</span>
                      </div>
                      <div className="h-2 bg-gray-100 rounded">
                        <div
                          className="h-2 bg-blue-500 rounded"
                          style={{ width: `${((e.importance_score ?? 0) / max) * 100}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>

              <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
                Generated clinical report
              </h2>
              <p className="text-sm mb-4">{report.summary}</p>

              <button
                className="text-xs text-gray-500 underline"
                onClick={() => setShowRaw(!showRaw)}
              >
                {showRaw ? 'hide' : 'show'} raw JSON
              </button>
              {showRaw && (
                <pre className="bg-gray-50 border border-gray-200 rounded-md p-3 mt-2 text-xs overflow-x-auto">
                  {JSON.stringify(report, null, 2)}
                </pre>
              )}
            </div>
          )}
        </div>
      )}

      {tab === 'history' && (
        <div>
          {historyLoading && <p className="text-gray-500 text-sm">Loading…</p>}
          {historyError && (
            <div className="bg-red-50 border border-red-300 text-red-800 text-sm rounded-md px-3 py-2">
              {historyError}
            </div>
          )}
          {!historyLoading && !historyError && history.length === 0 && (
            <p className="text-gray-500 text-sm">No predictions stored yet — run a note first.</p>
          )}
          {!historyLoading && history.length > 0 && (
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="text-left text-gray-500 border-b border-gray-200">
                  <th className="py-2 pr-4">ID</th>
                  <th className="py-2 pr-4">Patient ID</th>
                  <th className="py-2 pr-4">Risk</th>
                  <th className="py-2 pr-4">Level</th>
                  <th className="py-2 pr-4">When</th>
                </tr>
              </thead>
              <tbody>
                {history.map((row) => (
                  <tr key={row.id} className="border-b border-gray-100">
                    <td className="py-2 pr-4">{row.id}</td>
                    <td className="py-2 pr-4">{row.patient_id}</td>
                    <td className="py-2 pr-4 font-mono">{row.predicted_risk.toFixed(3)}</td>
                    <td className="py-2 pr-4">
                      <RiskBadge level={row.risk_level} />
                    </td>
                    <td className="py-2 pr-4 text-gray-500">{row.created_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
