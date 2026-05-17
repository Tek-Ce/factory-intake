import { NavLink, Outlet, Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard, MapPin, Truck, Users, Route, TreePine,
  ClipboardList, Scale, FileSpreadsheet, Flag, LogOut, Menu
} from 'lucide-react';
import { useState } from 'react';

const nav = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/factories', icon: TreePine, label: 'Factories' },
  { to: '/routes', icon: Route, label: 'Routes' },
  { to: '/points', icon: MapPin, label: 'Picking Points' },
  { to: '/farmers', icon: Users, label: 'Farmers' },
  { to: '/staff', icon: Users, label: 'Staff' },
  { to: '/tractors', icon: Truck, label: 'Tractors' },
  { to: '/trips', icon: ClipboardList, label: 'Trips' },
  { to: '/reconciliation', icon: Scale, label: 'Reconciliation' },
  { to: '/exports', icon: FileSpreadsheet, label: 'Exports' },
  { to: '/flags', icon: Flag, label: 'Flags' },
];

export default function Layout() {
  const { staff, logout } = useAuth();
  const [open, setOpen] = useState(false);

  if (!staff) return <Navigate to="/login" />;

  return (
    <div className="flex h-screen bg-gray-50">
      <aside className={`${open ? 'translate-x-0' : '-translate-x-full'} md:translate-x-0 fixed md:static z-30 w-64 h-full bg-white border-r border-gray-200 flex flex-col transition-transform`}>
        <div className="p-4 border-b border-gray-200">
          <h1 className="text-lg font-bold text-green-800">Intake System</h1>
          <p className="text-xs text-gray-500 mt-1">{staff.name} ({staff.role})</p>
        </div>
        <nav className="flex-1 overflow-y-auto py-2">
          {nav.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 text-sm ${
                  isActive
                    ? 'bg-green-50 text-green-800 font-medium border-r-2 border-green-700'
                    : 'text-gray-600 hover:bg-gray-50'
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>
        <button onClick={logout} className="flex items-center gap-3 px-4 py-3 text-sm text-red-600 hover:bg-red-50 border-t border-gray-200">
          <LogOut size={18} /> Logout
        </button>
      </aside>
      {open && <div className="fixed inset-0 bg-black/30 z-20 md:hidden" onClick={() => setOpen(false)} />}
      <main className="flex-1 overflow-y-auto">
        <header className="md:hidden flex items-center gap-3 p-4 bg-white border-b border-gray-200">
          <button onClick={() => setOpen(true)}><Menu size={24} /></button>
          <h1 className="text-lg font-bold text-green-800">Intake</h1>
        </header>
        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
