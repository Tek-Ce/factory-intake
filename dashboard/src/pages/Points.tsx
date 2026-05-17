import { useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from '../context/AuthContext';

interface Point {
  id: number;
  name: string;
  route_id: number;
  radius_m: number;
  sequence_no: number;
  status: string;
}

export default function Points() {
  const { factoryId } = useAuth();
  const [items, setItems] = useState<Point[]>([]);
  const [routes, setRoutes] = useState<any[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', route_id: '', latitude: '', longitude: '', radius_m: '100', sequence_no: '0' });
  const [editing, setEditing] = useState<number | null>(null);

  const load = () => {
    const params = factoryId ? { factory_id: factoryId } : {};
    api.get('/registry/routes', { params }).then(r => {
      const rts = r.data.data || [];
      setRoutes(rts);
      if (rts.length > 0) {
        api.get('/registry/picking-points', { params: { route_id: rts[0].id } }).then(r2 => setItems(r2.data.data || []));
      }
    }).catch(() => {});
  };

  const [selectedRoute, setSelectedRoute] = useState<number | null>(null);

  const loadPoints = (routeId: number) => {
    setSelectedRoute(routeId);
    api.get('/registry/picking-points', { params: { route_id: routeId } }).then(r => setItems(r.data.data || [])).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = {
      name: form.name, route_id: parseInt(form.route_id),
      latitude: form.latitude ? parseFloat(form.latitude) : null,
      longitude: form.longitude ? parseFloat(form.longitude) : null,
      radius_m: parseFloat(form.radius_m),
      sequence_no: parseInt(form.sequence_no),
    };
    if (editing) {
      await api.put(`/registry/picking-points/${editing}`, body);
    } else {
      await api.post('/registry/picking-points', body);
    }
    setForm({ name: '', route_id: '', latitude: '', longitude: '', radius_m: '100', sequence_no: '0' });
    setShowForm(false);
    setEditing(null);
    if (selectedRoute) loadPoints(selectedRoute);
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Picking Points</h2>
        <button onClick={() => { setShowForm(!showForm); setEditing(null); }}
          className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
          {showForm ? 'Cancel' : '+ Add Point'}
        </button>
      </div>

      <div className="flex gap-2 mb-4 flex-wrap">
        {routes.map(r => (
          <button key={r.id} onClick={() => loadPoints(r.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium ${selectedRoute === r.id ? 'bg-green-700 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
            {r.name}
          </button>
        ))}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <input placeholder="Name" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <select value={form.route_id} onChange={e => setForm({ ...form, route_id: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">Select Route</option>
            {routes.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>
          <input placeholder="Sequence #" value={form.sequence_no} onChange={e => setForm({ ...form, sequence_no: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Latitude" value={form.latitude} onChange={e => setForm({ ...form, latitude: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Longitude" value={form.longitude} onChange={e => setForm({ ...form, longitude: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Radius (m)" value={form.radius_m} onChange={e => setForm({ ...form, radius_m: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <button type="submit" className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800 sm:col-span-3">
            {editing ? 'Update' : 'Create'}
          </button>
        </form>
      )}

      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500">
            <tr>
              <th className="text-left px-4 py-2">Name</th>
              <th className="text-left px-4 py-2">Seq</th>
              <th className="text-left px-4 py-2">Radius</th>
              <th className="text-left px-4 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map(p => (
              <tr key={p.id} className="hover:bg-gray-50">
                <td className="px-4 py-2">{p.name}</td>
                <td className="px-4 py-2">{p.sequence_no}</td>
                <td className="px-4 py-2">{p.radius_m}m</td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${p.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-700'}`}>
                    {p.status}
                  </span>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={4} className="px-4 py-8 text-center text-gray-400">{selectedRoute ? 'No points on this route' : 'Select a route'}</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
