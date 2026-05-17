import { useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from '../context/AuthContext';

interface RouteItem {
  id: number;
  name: string;
  factory_id: number;
  status: string;
}

export default function RoutesPage() {
  const { factoryId } = useAuth();
  const [items, setItems] = useState<RouteItem[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '' });
  const [editing, setEditing] = useState<number | null>(null);

  const load = () => {
    const params = factoryId ? { factory_id: factoryId } : {};
    api.get('/registry/routes', { params }).then(r => setItems(r.data.data || [])).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = { name: form.name, factory_id: factoryId };
    if (editing) {
      await api.put(`/registry/routes/${editing}`, body);
    } else {
      await api.post('/registry/routes', body);
    }
    setForm({ name: '' });
    setShowForm(false);
    setEditing(null);
    load();
  };

  const startEdit = (r: RouteItem) => {
    setForm({ name: r.name });
    setEditing(r.id);
    setShowForm(true);
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Routes</h2>
        <button onClick={() => { setShowForm(!showForm); setEditing(null); setForm({ name: '' }); }}
          className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
          {showForm ? 'Cancel' : '+ Add Route'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input placeholder="Route Name" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <button type="submit" className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
            {editing ? 'Update' : 'Create'}
          </button>
        </form>
      )}

      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500">
            <tr>
              <th className="text-left px-4 py-2">Name</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-left px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map(r => (
              <tr key={r.id} className="hover:bg-gray-50">
                <td className="px-4 py-2">{r.name}</td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${r.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-700'}`}>
                    {r.status}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <button onClick={() => startEdit(r)} className="text-blue-600 hover:underline text-xs">Edit</button>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={3} className="px-4 py-8 text-center text-gray-400">No routes</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
