import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode
} from "react";
import { api, clearToken, getToken, setToken } from "../lib/api";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    const onUnauthorized = () => {
      if (!cancelled) setUser(null);
    };
    window.addEventListener("flagsleuth:unauthorized", onUnauthorized);

    if (!getToken()) {
      setLoading(false);
      return () => {
        cancelled = true;
        window.removeEventListener("flagsleuth:unauthorized", onUnauthorized);
      };
    }

    api
      .me()
      .then((loaded) => {
        if (!cancelled) setUser(loaded);
      })
      .catch(() => {
        clearToken();
        if (!cancelled) setUser(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      window.removeEventListener("flagsleuth:unauthorized", onUnauthorized);
    };
  }, []);

  const login = async (email: string, password: string) => {
    const response = await api.login(email, password);
    setToken(response.access_token);
    setUser(response.user);
  };

  const logout = () => {
    clearToken();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (value === null) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return value;
}
