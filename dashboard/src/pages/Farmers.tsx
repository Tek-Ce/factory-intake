import { useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from '../context/AuthContext';

interface Farmer {
  id: number;
  farmer_code: string;
  name: string;
  phone: string | null;
  expected_yield_min: number;
  expected_yield_max: number;
  status: string;
}

export default function Farmers() {
  const { factoryId } = useAuth();
  const [items, setItems] = useState<Farmer[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ farmer_code: '', name: '', phone: '', expected_yield_min: '10', expected_yield_max: '200' });
  const [editing, setEditing] = useState<number | null>(null);

  const load = () => {
    const params = factoryId ? { factory_id: factoryId } : {};
    api.get('/registry/farmers', { params }).then(r => setItems(r.data.data || [])).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = {
      farmer_code: form.farmer_code, name: form.name,
      phone: form.phone || null,
      factory_id: factoryId,
      expected_yield_min: parseFloat(form.expected_yield_min),
      expected_yield_max: parseFloat(form.expected_yield_max),
    };
    if (editing) {
      await api.put(`/registry/farmers/${editing}`, body);
    } else {
      await api.post('/registry/farmers', body);
    }
    setForm({ farmer_code: '', name: '', phone: '', expected_yield_min: '10', expected_yield_max: '200' });
    setShowForm(false);
    setEditing(null);
    load();
  };

  const startEdit = (f: Farmer) => {
    setForm({
      farmer_code: f.farmer_code, name: f.name, phone: f.phone || '',
      expected_yield_min: f.expected_yield_min.toString(), expected_yield_max: f.expected_yield_max.toString(),
    });
    setEditing(f.id);
    setShowForm(true);
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Farmers</h2>
        <button onClick={() => { setShowForm(!showForm); setEditing(null); setForm({ farmer_code: '', name: '', phone: '', expected_yield_min: '10', expected_yield_max: '200' }); }}
          className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
          {showForm ? 'Cancel' : '+ Add Farmer'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <input placeholder="Farmer Code" value={form.farmer_code} onChange={e => setForm({ ...form, farmer_code: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Name" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Phone" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Min Yield (kg)" value={form.expected_yield_min} onChange={e => setForm({ ...form, expected_yield_min: e.target.value })}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Max Yield (kg)" value={form.expected_yield_max} onChange={e => setForm({ ...form, expected_yield_max: e.target.value })}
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
              <th className="text-left px-4 py-2">Code</th>
              <th className="text-left px-4 py-2">Name</th>
              <th className="text-left px-4 py-2">Phone</th>
              <th className="text-left px-4 py-2">Yield Range</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-left px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map(f => (
              <tr key={f.id} className="hover:bg-gray-50">
                <td className="px-4 py-2 font-mono text-xs">{f.farmer_code}</td>
                <td className="px-4 py-2">{f.name}</td>
                <td className="px-4 py-2">{f.phone || '-'}</td>
                <td className="px-4 py-2 text-xs">{f.expected_yield_min} - {f.expected_yield_max} kg</td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${f.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-700'}`}>
                    {f.status}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <button onClick={() => startEdit(f)} className="text-blue-600 hover:underline text-xs">Edit</button>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">No farmers</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
