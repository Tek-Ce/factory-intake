import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Factories from './pages/Factories';
import RoutesPage from './pages/Routes';
import Points from './pages/Points';
import Farmers from './pages/Farmers';
import Staff from './pages/Staff';
import Tractors from './pages/Tractors';
import Trips from './pages/Trips';
import Reconciliation from './pages/Reconciliation';
import Exports from './pages/Exports';
import Flags from './pages/Flags';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/factories" element={<Factories />} />
          <Route path="/routes" element={<RoutesPage />} />
          <Route path="/points" element={<Points />} />
          <Route path="/farmers" element={<Farmers />} />
          <Route path="/staff" element={<Staff />} />
          <Route path="/tractors" element={<Tractors />} />
          <Route path="/trips" element={<Trips />} />
          <Route path="/reconciliation" element={<Reconciliation />} />
          <Route path="/exports" element={<Exports />} />
          <Route path="/flags" element={<Flags />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
