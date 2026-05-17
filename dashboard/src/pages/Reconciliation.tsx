import { useEffect, useState } from 'react';
import api from '../lib/api';

interface Trip {
  id: number;
  trip_code: string;
  status: string;
  weighbridge_kg: number | null;
  reconciliation_variance_kg: number | null;
}

export default function Reconciliation() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [weighbridge, setWeighbridge] = useState<Record<number, string>>({});
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [message, setMessage] = useState('');

  const load = () => api.get('/trips').then(r => setTrips(r.data.data || [])).catch(() => {});

  useEffect(() => { load(); }, []);

  const closedTrips = trips.filter(t => t.status === 'closed' || t.status === 'reconciled');

  const setWB = async (tripId: number) => {
    const kg = parseFloat(weighbridge[tripId]);
    if (isNaN(kg)) return;
    try {
      await api.post(`/reconciliation/${tripId}/weighbridge`, { weighbridge_kg: kg });
      setMessage(`Weighbridge set for trip ${tripId}`);
      load();
    } catch (err: any) {
      setMessage(err.response?.data?.message || 'Error setting weighbridge');
    }
  };

  const reconcile = async (tripId: number) => {
    try {
      await api.post(`/reconciliation/${tripId}/reconcile`, { notes: notes[tripId] || '' });
      setMessage(`Trip ${tripId} reconciled`);
      load();
    } catch (err: any) {
      setMessage(err.response?.data?.message || 'Error reconciling');
    }
  };

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-800 mb-6">Reconciliation</h2>

      {message && (
        <div className="bg-blue-50 text-blue-700 text-sm p-3 rounded-lg mb-4">
          {message}
          <button onClick={() => setMessage('')} className="ml-2 text-blue-500 hover:underline">dismiss</button>
        </div>
      )}

      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500">
            <tr>
              <th className="text-left px-4 py-2">Trip Code</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-right px-4 py-2">Weighbridge (kg)</th>
              <th className="text-right px-4 py-2">Variance (kg)</th>
              <th className="text-left px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {closedTrips.map(t => (
              <tr key={t.id} className="hover:bg-gray-50">
                <td className="px-4 py-2 font-mono text-xs">{t.trip_code}</td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                    t.status === 'reconciled' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'
                  }`}>{t.status}</span>
                </td>
                <td className="px-4 py-2 text-right">{t.weighbridge_kg ?? '-'}</td>
                <td className="px-4 py-2 text-right">
                  {t.reconciliation_variance_kg != null ? (
                    <span className={Math.abs(t.reconciliation_variance_kg) > 2 ? 'text-red-600 font-medium' : ''}>
                      {t.reconciliation_variance_kg.toFixed(2)}
                    </span>
                  ) : '-'}
                </td>
                <td className="px-4 py-2">
                  {t.status === 'closed' && !t.weighbridge_kg && (
                    <div className="flex gap-2 items-center">
                      <input type="number" step="0.001" placeholder="kg"
                        value={weighbridge[t.id] || ''}
                        onChange={e => setWeighbridge({ ...weighbridge, [t.id]: e.target.value })}
                        className="border border-gray-300 rounded px-2 py-1 text-xs w-24" />
                      <button onClick={() => setWB(t.id)} className="text-green-600 hover:underline text-xs">Set</button>
                    </div>
                  )}
                  {t.status === 'closed' && t.weighbridge_kg && (
                    <div className="flex gap-2 items-center">
                      <input placeholder="Notes (optional)"
                        value={notes[t.id] || ''}
                        onChange={e => setNotes({ ...notes, [t.id]: e.target.value })}
                        className="border border-gray-300 rounded px-2 py-1 text-xs w-32" />
                      <button onClick={() => reconcile(t.id)} className="text-green-600 hover:underline text-xs font-medium">Reconcile</button>
                    </div>
                  )}
                  {t.status === 'reconciled' && (
                    <span className="text-green-600 text-xs">Done</span>
                  )}
                </td>
              </tr>
            ))}
            {closedTrips.length === 0 && (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">No closed trips to reconcile</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
