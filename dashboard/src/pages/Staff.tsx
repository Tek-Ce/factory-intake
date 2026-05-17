import { useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from '../context/AuthContext';

interface StaffMember {
  id: number;
  staff_code: string;
  name: string;
  phone: string;
  role: string;
  factory_id: number | null;
  status: string;
}

export default function Staff() {
  const { factoryId } = useAuth();
  const [items, setItems] = useState<StaffMember[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ staff_code: '', name: '', phone: '', role: 'clerk', password: '' });
  const [editing, setEditing] = useState<number | null>(null);

  const load = () => {
    const params = factoryId ? { factory_id: factoryId } : {};
    api.get('/registry/staff', { params }).then(r => setItems(r.data.data || [])).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const body: any = {
      staff_code: form.staff_code, name: form.name, phone: form.phone, role: form.role,
      factory_id: factoryId,
    };
    if (form.password) body.password = form.password;
    if (editing) {
      await api.put(`/registry/staff/${editing}`, body);
    } else {
      await api.post('/registry/staff', body);
    }
    setForm({ staff_code: '', name: '', phone: '', role: 'clerk', password: '' });
    setShowForm(false);
    setEditing(null);
    load();
  };

  const startEdit = (s: StaffMember) => {
    setForm({ staff_code: s.staff_code, name: s.name, phone: s.phone, role: s.role, password: '' });
    setEditing(s.id);
    setShowForm(true);
  };

  const roles = ['clerk', 'driver', 'supervisor', 'manager'];

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-gray-800">Staff</h2>
        <button onClick={() => { setShowForm(!showForm); setEditing(null); setForm({ staff_code: '', name: '', phone: '', role: 'clerk', password: '' }); }}
          className="bg-green-700 text-white px-4 py-2 rounded-lg text-sm hover:bg-green-800">
          {showForm ? 'Cancel' : '+ Add Staff'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 p-5 mb-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <input placeholder="Staff Code (e.g. CLK-001)" value={form.staff_code} onChange={e => setForm({ ...form, staff_code: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Name" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Phone" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
          <select value={form.role} onChange={e => setForm({ ...form, role: e.target.value })} required
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            {roles.map(r => <option key={r} value={r}>{r}</option>)}
          </select>
          <input placeholder="Password" type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })}
            required={!editing} className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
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
              <th className="text-left px-4 py-2">Role</th>
              <th className="text-left px-4 py-2">Status</th>
              <th className="text-left px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map(s => (
              <tr key={s.id} className="hover:bg-gray-50">
                <td className="px-4 py-2 font-mono text-xs">{s.staff_code}</td>
                <td className="px-4 py-2">{s.name}</td>
                <td className="px-4 py-2">{s.phone}</td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                    s.role === 'manager' ? 'bg-blue-100 text-blue-800' :
                    s.role === 'supervisor' ? 'bg-yellow-100 text-yellow-800' :
                    s.role === 'super_admin' ? 'bg-purple-100 text-purple-800' :
                    'bg-gray-100 text-gray-700'
                  }`}>{s.role}</span>
                </td>
                <td className="px-4 py-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${s.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-700'}`}>
                    {s.status}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <button onClick={() => startEdit(s)} className="text-blue-600 hover:underline text-xs">Edit</button>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">No staff</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
