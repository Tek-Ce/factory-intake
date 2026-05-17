import { useEffect, useState } from 'react';
import api from '../lib/api';

interface Tractor {
  id: number;
  registration_no: string;
  capacity_kg: number;
  status: string;
}

export default function Tractors() {
  const [items, setItems] = useState<Tractor[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ registration_no: '', capacity_kg: '5000' });
  const [editing, setEditing] = useState<number | null>(null);

  const load = () => api.get('/registry/tractors').then(r => setItems(r.data.data || [])).catch(() => {});

  useEffect(() => { load(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = { registration_no: form.registration_no, capacity_kg: parseFloat(form.capacity_kg) };
    if (editing) {
      await api.put(`/registry/tractors/${editing}`, body);
    } else {
      await api.post('/registry/tractors', body);
    }
    setForm({ registration_no: '', capacity_kg: '5000' });
    setShowForm(false);
    setEditing(null);
    load();
  };

  const startEdit = (t: Tractor) => {
    setForm({ registration_no: t.registration_no, capacity_kg: t.capacity_kg.toString() });
    setEditing(t.id);
    setShowForm(true);
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Tractors</h2>
        <button onClick={() => { setShowForm(!showForm); setEditing(null); setForm({ registration_no: '', capacity_kg: '5000' }); }}
          className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
          {showForm ? 'Cancel' : '+ Add Tractor'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input placeholder="Registration (e.g. KBZ-123T)" value={form.registration_no} onChange={e => setForm({ ...form, registration_no: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Capacity (kg)" value={form.capacity_kg} onChange={e => setForm({ ...form, capacity_kg: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <button type="submit" className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800 sm:col-span-2">
            {editing ? 'Update' : 'Create'}
          </button>
        </form>
      )}

      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500">
            <tr>
              <th className="text-left px-4 py-2">Registration</th>
              <th className="text-left px-4 py-2">Capacity (kg)</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-left px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map(t => (
              <tr key={t.id} className="hover:bg-gray-50">
                <td className="px-4 py-2 font-mono">{t.registration_no}</td>
                <td className="px-4 py-2">{t.capacity_kg}</td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${t.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-700'}`}>
                    {t.status}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <button onClick={() => startEdit(t)} className="text-blue-600 hover:underline text-xs">Edit</button>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={4} className="px-4 py-8 text-center text-gray-400">No tractors</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
