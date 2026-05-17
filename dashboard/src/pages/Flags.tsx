import { useEffect, useState } from 'react';
import api from '../lib/api';

interface Flag {
  id: number;
  entity_type: string;
  entity_id: number;
  rule_code: string;
  severity: string;
  message: string;
  state: string;
  detected_at: string;
}

export default function Flags() {
  const [flags, setFlags] = useState<Flag[]>([]);
  const [filter, setFilter] = useState<string>('all');

  const load = () => api.get('/flags').then(r => setFlags(r.data.data || [])).catch(() => {});

  useEffect(() => { load(); }, []);

  const updateState = async (id: number, state: string) => {
    try {
      await api.patch(`/flags/${id}`, { state });
      load();
    } catch (err: any) {
      alert(err.response?.data?.detail?.message || err.response?.data?.detail || 'Failed to update flag');
    }
  };

  const filtered = filter === 'all' ? flags : flags.filter(f => f.state === filter);

  const stateColor = (s: string) => {
    if (s === 'open') return 'bg-red-100 text-red-800';
    if (s === 'investigating') return 'bg-yellow-100 text-yellow-800';
    if (s === 'cleared') return 'bg-green-100 text-green-800';
    if (s === 'upheld') return 'bg-purple-100 text-purple-800';
    return 'bg-gray-100 text-gray-700';
  };

  const sevColor = (s: string) => {
    if (s === 'high') return 'text-red-600';
    if (s === 'medium') return 'text-yellow-600';
    return 'text-gray-600';
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Flags</h2>
        <div className="flex gap-2">
          {['all', 'open', 'investigating', 'cleared', 'upheld'].map(s => (
            <button key={s} onClick={() => setFilter(s)}
              className={`px-3 py-1 rounded-lg text-xs font-medium ${filter === s ? 'bg-green-700 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
              {s}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        {filtered.map(f => (
          <div key={f.id} className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="flex justify-between items-start">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${stateColor(f.state)}`}>{f.state}</span>
                  <span className={`text-xs font-medium ${sevColor(f.severity)}`}>{f.severity}</span>
                  <span className="text-xs text-gray-400 font-mono">{f.rule_code}</span>
                </div>
                <p className="text-sm text-gray-700">{f.message}</p>
                <p className="text-xs text-gray-400 mt-1">
                  {f.entity_type} #{f.entity_id} — {new Date(f.detected_at).toLocaleString()}
                </p>
              </div>
              <div className="flex gap-2 shrink-0">
                {f.state === 'open' && (
                  <>
                    <button onClick={() => updateState(f.id, 'investigating')} className="text-yellow-600 hover:underline text-xs">Investigate</button>
                    <button onClick={() => updateState(f.id, 'cleared')} className="text-green-600 hover:underline text-xs">Clear</button>
                  </>
                )}
                {f.state === 'investigating' && (
                  <>
                    <button onClick={() => updateState(f.id, 'cleared')} className="text-green-600 hover:underline text-xs">Clear</button>
                    <button onClick={() => updateState(f.id, 'upheld')} className="text-purple-600 hover:underline text-xs">Uphold</button>
                  </>
                )}
              </div>
            </div>
          </div>
        ))}
        {filtered.length === 0 && (
          <div className="bg-white rounded-xl border border-gray-200 p-8 text-center text-gray-400 text-sm">
            No flags {filter !== 'all' ? `with state "${filter}"` : ''}
          </div>
        )}
      </div>
    </div>
  );
}
