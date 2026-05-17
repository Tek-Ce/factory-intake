import { useEffect, useState } from 'react';
import api from '../lib/api';

interface Trip {
  id: number;
  trip_code: string;
  status: string;
}

export default function Exports() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [downloading, setDownloading] = useState<number | null>(null);

  useEffect(() => {
    api.get('/trips').then(r => setTrips(r.data.data || [])).catch(() => {});
  }, []);

  const reconciledTrips = trips.filter(t => t.status === 'reconciled');

  const downloadManifest = async (tripId: number) => {
    setDownloading(tripId);
    try {
      const r = await api.get(`/exports/trip/${tripId}/manifest`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([r.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `trip_${tripId}_manifest.xlsx`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch {
      alert('Failed to download');
    } finally {
      setDownloading(null);
    }
  };

  const downloadFarmerRecon = async (tripId: number) => {
    setDownloading(tripId);
    try {
      const r = await api.get(`/exports/trip/${tripId}/farmer-reconciliation`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([r.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `trip_${tripId}_farmer_recon.xlsx`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch {
      alert('Failed to download');
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-800 mb-6">Exports</h2>

      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500">
            <tr>
              <th className="text-left px-4 py-2">Trip Code</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-left px-4 py-2">Downloads</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {reconciledTrips.map(t => (
              <tr key={t.id} className="hover:bg-gray-50">
                <td className="px-4 py-2 font-mono text-xs">{t.trip_code}</td>
                <td className="px-4 py-2">
                  <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                    {t.status}
                  </span>
                </td>
                <td className="px-4 py-2 space-x-3">
                  <button onClick={() => downloadManifest(t.id)}
                    disabled={downloading === t.id}
                    className="text-blue-600 hover:underline text-xs disabled:opacity-50">
                    Trip Manifest
                  </button>
                  <button onClick={() => downloadFarmerRecon(t.id)}
                    disabled={downloading === t.id}
                    className="text-blue-600 hover:underline text-xs disabled:opacity-50">
                    Farmer Reconciliation
                  </button>
                </td>
              </tr>
            ))}
            {reconciledTrips.length === 0 && (
              <tr><td colSpan={3} className="px-4 py-8 text-center text-gray-400">No reconciled trips to export</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
