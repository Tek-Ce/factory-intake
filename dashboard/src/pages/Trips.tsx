import { useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from '../context/AuthContext';

interface SessionItem {
  id: number;
  farmer_id: number;
  status: string;
  total_kg: number;
  chunk_count: number;
}

interface Trip {
  id: number;
  trip_code: string;
  status: string;
  tractor_id: number;
  route_id: number;
  weighbridge_kg: number | null;
  reconciliation_variance_kg: number | null;
  created_at: string;
}

export default function Trips() {
  const { factoryId } = useAuth();
  const [trips, setTrips] = useState<Trip[]>([]);
  const [selected, setSelected] = useState<Trip | null>(null);
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [routes, setRoutes] = useState<any[]>([]);
  const [tractors, setTractors] = useState<any[]>([]);
  const [staffList, setStaffList] = useState<any[]>([]);
  const [showDispatch, setShowDispatch] = useState(false);
  const [form, setForm] = useState({ route_id: '', tractor_id: '', clerk_id: '', driver_id: '', supervisor_id: '' });

  const load = () => {
    api.get('/trips').then(r => setTrips(r.data.data || [])).catch(() => {});
    const params = factoryId ? { factory_id: factoryId } : {};
    api.get('/registry/routes', { params }).then(r => setRoutes(r.data.data || [])).catch(() => {});
    api.get('/registry/tractors').then(r => setTractors(r.data.data || [])).catch(() => {});
    api.get('/registry/staff', { params }).then(r => setStaffList(r.data.data || [])).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const selectTrip = async (t: Trip) => {
    setSelected(t);
    try {
      const r = await api.get('/sessions', { params: { trip_id: t.id } });
      setSessions(r.data.data || []);
    } catch {
      setSessions([]);
    }
  };

  const dispatch = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/trips', {
      route_id: parseInt(form.route_id),
      tractor_id: parseInt(form.tractor_id),
      scheduled_date: new Date().toISOString(),
      clerk_id: parseInt(form.clerk_id),
      driver_id: parseInt(form.driver_id),
      supervisor_id: parseInt(form.supervisor_id),
    });
    setShowDispatch(false);
    setForm({ route_id: '', tractor_id: '', clerk_id: '', driver_id: '', supervisor_id: '' });
    load();
  };

  const openTrip = async (id: number) => {
    await api.post(`/trips/${id}/open`, {});
    load();
    if (selected?.id === id) selectTrip({ ...selected, status: 'open' });
  };

  const closeTrip = async (id: number) => {
    try {
      await api.post(`/trips/${id}/close`);
      load();
      if (selected?.id === id) {
        const r = await api.get(`/trips/${id}`);
        setSelected(r.data.data);
      }
    } catch (err: any) {
      alert(err.response?.data?.detail?.message || err.response?.data?.detail || 'Cannot close trip');
    }
  };

  const statusColor = (s: string) => {
    if (s === 'reconciled') return 'bg-green-100 text-green-800';
    if (s === 'closed') return 'bg-blue-100 text-blue-800';
    if (s === 'open') return 'bg-yellow-100 text-yellow-800';
    if (s === 'dispatched') return 'bg-orange-100 text-orange-800';
    return 'bg-gray-100 text-gray-700';
  };

  const clerks = staffList.filter(s => s.role === 'clerk');
  const drivers = staffList.filter(s => s.role === 'driver');
  const supervisors = staffList.filter(s => s.role === 'supervisor');

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Trips</h2>
        <button onClick={() => setShowDispatch(!showDispatch)}
          className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
          {showDispatch ? 'Cancel' : '+ Dispatch Trip'}
        </button>
      </div>

      {showDispatch && (
        <form onSubmit={dispatch} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <select value={form.route_id} onChange={e => setForm({ ...form, route_id: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">Select Route</option>
            {routes.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>
          <select value={form.tractor_id} onChange={e => setForm({ ...form, tractor_id: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">Select Tractor</option>
            {tractors.map(t => <option key={t.id} value={t.id}>{t.registration_no}</option>)}
          </select>
          <select value={form.clerk_id} onChange={e => setForm({ ...form, clerk_id: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">Select Clerk</option>
            {clerks.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select value={form.driver_id} onChange={e => setForm({ ...form, driver_id: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">Select Driver</option>
            {drivers.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select value={form.supervisor_id} onChange={e => setForm({ ...form, supervisor_id: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">Select Supervisor</option>
            {supervisors.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <button type="submit" className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
            Dispatch
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl border border-gray-200 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-gray-500">
              <tr>
                <th className="text-left px-4 py-2">Trip Code</th>
                <th className="text-left px-4 py-2">Route</th>
                <th className="text-left px-4 py-2">Status</th>
                <th className="text-right px-4 py-2">Weighbridge</th>
                <th className="text-left px-4 py-2">Date</th>
                <th className="text-left px-4 py-2">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {trips.map(t => (
                <tr key={t.id} className={`hover:bg-gray-50 cursor-pointer ${selected?.id === t.id ? 'bg-green-50' : ''}`}
                  onClick={() => selectTrip(t)}>
                  <td className="px-4 py-2 font-mono text-xs">{t.trip_code}</td>
                  <td className="px-4 py-2">{routes.find(r => r.id === t.route_id)?.name || t.route_id}</td>
                  <td className="px-4 py-2">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColor(t.status)}`}>{t.status}</span>
                  </td>
                  <td className="px-4 py-2 text-right">{t.weighbridge_kg ?? '-'}</td>
                  <td className="px-4 py-2 text-gray-500 text-xs">{new Date(t.created_at).toLocaleDateString()}</td>
                  <td className="px-4 py-2 space-x-2" onClick={e => e.stopPropagation()}>
                    {t.status === 'dispatched' && (
                      <button onClick={() => openTrip(t.id)} className="text-green-600 hover:underline text-xs">Open</button>
                    )}
                    {t.status === 'open' && (
                      <button onClick={() => closeTrip(t.id)} className="text-blue-600 hover:underline text-xs">Close</button>
                    )}
                  </td>
                </tr>
              ))}
              {trips.length === 0 && <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">No trips</td></tr>}
            </tbody>
          </table>
        </div>

        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">
            {selected ? `Sessions — ${selected.trip_code}` : 'Select a trip'}
          </h3>
          {selected ? (
            sessions.length > 0 ? (
              <div className="space-y-3">
                {sessions.map(s => (
                  <div key={s.id} className="border border-gray-100 rounded-lg p-3">
                    <div className="flex justify-between items-center">
                      <span className="text-xs text-gray-500">Session #{s.id}</span>
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        s.status === 'closed' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                      }`}>{s.status}</span>
                    </div>
                    <p className="text-sm mt-1"><strong>{s.total_kg} kg</strong> ({s.chunk_count} chunks)</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-400 text-center py-8">No sessions</p>
            )
          ) : (
            <p className="text-sm text-gray-400 text-center py-8">Click a trip to view sessions</p>
          )}
        </div>
      </div>
    </div>
  );
}
