import { createContext, useContext, useState, useEffect, type ReactNode } from 'react';
import api from '../lib/api';

interface Staff {
  staff_id: number;
  role: string;
  name: string;
  factory_id: number | null;
}

interface AuthCtx {
  staff: Staff | null;
  factoryId: number | null;
  login: (phone: string, password: string) => Promise<void>;
  logout: () => void;
  loading: boolean;
}

const AuthContext = createContext<AuthCtx>({} as AuthCtx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [staff, setStaff] = useState<Staff | null>(null);
  const [factoryId, setFactoryId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const resolveFactory = async (s: Staff) => {
    if (s.factory_id) {
      setFactoryId(s.factory_id);
      return;
    }
    try {
      const r = await api.get('/registry/factories');
      const factories = r.data.data || [];
      if (factories.length > 0) {
        setFactoryId(factories[0].id);
      }
    } catch { /* no factory yet */ }
  };

  useEffect(() => {
    const token = localStorage.getItem('token');
    const saved = localStorage.getItem('staff');
    if (token && saved) {
      const s = JSON.parse(saved);
      setStaff(s);
      resolveFactory(s).finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (phone: string, password: string) => {
    const { data } = await api.post('/auth/login', { phone, password });
    localStorage.setItem('token', data.access_token);
    const s: Staff = {
      staff_id: data.staff_id,
      role: data.role,
      name: data.name,
      factory_id: data.factory_id ?? null,
    };
    localStorage.setItem('staff', JSON.stringify(s));
    setStaff(s);
    await resolveFactory(s);
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('staff');
    setStaff(null);
    setFactoryId(null);
  };

  return (
    <AuthContext.Provider value={{ staff, factoryId, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
