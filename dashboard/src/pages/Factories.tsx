import { useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from '../context/AuthContext';

interface Factory {
  id: number;
  name: string;
  code: string;
  status: string;
  created_at: string;
}

export default function Factories() {
  const { staff, factoryId } = useAuth();
  const [items, setItems] = useState<Factory[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', code: '', latitude: '', longitude: '' });

  const isSuperAdmin = staff?.role === 'super_admin';

  const load = () => api.get('/registry/factories').then(r => setItems(r.data.data || [])).catch(() => {});

  useEffect(() => { load(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/registry/factories', {
      name: form.name,
      code: form.code,
      latitude: form.latitude ? parseFloat(form.latitude) : null,
      longitude: form.longitude ? parseFloat(form.longitude) : null,
    });
    setForm({ name: '', code: '', latitude: '', longitude: '' });
    setShowForm(false);
    window.location.reload();
  };

  const deleteFactory = async (id: number) => {
    if (!confirm('This will deactivate the factory and ALL its routes, picking points, farmers, staff, and tractors. Continue?')) return;
    await api.delete(`/registry/factories/${id}`);
    window.location.reload();
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Factory</h2>
        {isSuperAdmin && !factoryId && items.length === 0 && (
          <button onClick={() => setShowForm(!showForm)}
            className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
            {showForm ? 'Cancel' : '+ Create Factory'}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input placeholder="Factory Name" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Code (e.g. KTF-001)" value={form.code} onChange={e => setForm({ ...form, code: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Latitude (optional)" value={form.latitude} onChange={e => setForm({ ...form, latitude: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Longitude (optional)" value={form.longitude} onChange={e => setForm({ ...form, longitude: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <button type="submit" className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800 sm:col-span-2">
            Create Factory
          </button>
        </form>
      )}

      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500">
            <tr>
              <th className="text-left px-4 py-2">Name</th>
              <th className="text-left px-4 py-2">Code</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-left px-4 py-2">Created</th>
              {isSuperAdmin && <th className="text-left px-4 py-2">Actions</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map(f => (
              <tr key={f.id} className="hover:bg-gray-50">
                <td className="px-4 py-2 font-medium">{f.name}</td>
                <td className="px-4 py-2 font-mono text-xs">{f.code}</td>
                <td className="px-4 py-2">
                  <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">{f.status}</span>
                </td>
                <td className="px-4 py-2 text-gray-500 text-xs">{new Date(f.created_at).toLocaleDateString()}</td>
                {isSuperAdmin && (
                  <td className="px-4 py-2">
                    <button onClick={() => deleteFactory(f.id)} className="text-red-600 hover:underline text-xs">
                      Delete
                    </button>
                  </td>
                )}
              </tr>
            ))}
            {items.length === 0 && (
              <tr><td colSpan={isSuperAdmin ? 5 : 4} className="px-4 py-8 text-center text-gray-400">No factory created yet</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
