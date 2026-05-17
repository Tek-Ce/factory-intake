import { useEffect, useState } from 'react';
import api from '../lib/api';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Truck, Users, ClipboardList, Scale } from 'lucide-react';

interface Trip {
  id: number;
  trip_code: string;
  status: string;
  weighbridge_kg: number | null;
  reconciliation_variance_kg: number | null;
  created_at: string;
}

const COLORS = ['#16a34a', '#2563eb', '#eab308', '#dc2626', '#8b5cf6'];

function StatCard({ icon: Icon, label, value, color }: { icon: any; label: string; value: string | number; color: string }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${color}`}><Icon size={20} className="text-white" /></div>
        <div>
          <p className="text-xs text-gray-500">{label}</p>
          <p className="text-2xl font-bold text-gray-800">{value}</p>
        </div>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [flags, setFlags] = useState<any[]>([]);

  useEffect(() => {
    api.get('/trips').then(r => setTrips(r.data.data || [])).catch(() => {});
    api.get('/flags').then(r => setFlags(r.data.data || [])).catch(() => {});
  }, []);

  const statusCounts = trips.reduce((acc: Record<string, number>, t) => {
    acc[t.status] = (acc[t.status] || 0) + 1;
    return acc;
  }, {});

  const pieData = Object.entries(statusCounts).map(([name, value]) => ({ name, value }));

  const recentTrips = trips.slice(0, 10).map(t => ({
    code: t.trip_code.slice(-6),
    weighbridge: t.weighbridge_kg || 0,
    variance: Math.abs(t.reconciliation_variance_kg || 0),
  }));

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-800 mb-6">Dashboard</h2>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard icon={ClipboardList} label="Total Trips" value={trips.length} color="bg-green-600" />
        <StatCard icon={Scale} label="Reconciled" value={statusCounts['reconciled'] || 0} color="bg-blue-600" />
        <StatCard icon={Truck} label="In Progress" value={statusCounts['in_progress'] || 0} color="bg-yellow-500" />
        <StatCard icon={Users} label="Open Flags" value={flags.filter(f => f.state === 'open').length} color="bg-red-500" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">Trip Status Distribution</h3>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" outerRadius={90} dataKey="value" label={({ name, value }) => `${name}: ${value}`}>
                  {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : <p className="text-gray-400 text-sm text-center py-16">No trips yet</p>}
        </div>

        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">Recent Trips - Weighbridge (kg)</h3>
          {recentTrips.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={recentTrips}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="code" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Bar dataKey="weighbridge" fill="#16a34a" name="Weighbridge" radius={[4, 4, 0, 0]} />
                <Bar dataKey="variance" fill="#dc2626" name="Variance" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : <p className="text-gray-400 text-sm text-center py-16">No data</p>}
        </div>
      </div>

      <div className="mt-6 bg-white rounded-xl border border-gray-200">
        <div className="p-4 border-b border-gray-200">
          <h3 className="text-sm font-semibold text-gray-700">Recent Trips</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-gray-500">
              <tr>
                <th className="text-left px-4 py-2">Code</th>
                <th className="text-left px-4 py-2">Status</th>
                <th className="text-right px-4 py-2">Weighbridge (kg)</th>
                <th className="text-right px-4 py-2">Variance (kg)</th>
                <th className="text-left px-4 py-2">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {trips.slice(0, 10).map(t => (
                <tr key={t.id} className="hover:bg-gray-50">
                  <td className="px-4 py-2 font-mono text-xs">{t.trip_code}</td>
                  <td className="px-4 py-2">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      t.status === 'reconciled' ? 'bg-green-100 text-green-800' :
                      t.status === 'closed' ? 'bg-blue-100 text-blue-800' :
                      t.status === 'in_progress' ? 'bg-yellow-100 text-yellow-800' :
                      'bg-gray-100 text-gray-700'
                    }`}>{t.status}</span>
                  </td>
                  <td className="px-4 py-2 text-right">{t.weighbridge_kg ?? '-'}</td>
                  <td className="px-4 py-2 text-right">{t.reconciliation_variance_kg ?? '-'}</td>
                  <td className="px-4 py-2 text-gray-500">{new Date(t.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
