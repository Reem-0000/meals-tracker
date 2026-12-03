import React, { createContext, useContext, useEffect, useState } from "react";
import { api, getStoredToken, setStoredToken, setUnauthorizedHandler } from "../lib/api";
import type { AuthConfig, UserPublic } from "../types/api";

interface AuthContextValue {
  user: UserPublic | null;
  authConfig: AuthConfig;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (
    email: string,
    password: string,
    displayName: string,
    inviteCode?: string
  ) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [authConfig, setAuthConfig] = useState<AuthConfig>({
    invite_required: false,
    ai_provider: "agy",
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      try {
        const cfg = await api.authConfig();
        if (active) setAuthConfig(cfg);
      } catch {
        // Ignore transient offline errors
      }
      const token = getStoredToken();
      if (token) {
        try {
          const me = await api.me();
          if (active) setUser(me);
        } catch {
          setStoredToken(null);
        }
      }
      if (active) setLoading(false);
    }
    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  async function login(email: string, password: string) {
    const res = await api.login({ email, password });
    setStoredToken(res.access_token);
    setUser(res.user);
  }

  async function register(
    email: string,
    password: string,
    displayName: string,
    inviteCode?: string
  ) {
    const res = await api.register({
      email,
      password,
      display_name: displayName,
      invite_code: inviteCode || undefined,
    });
    setStoredToken(res.access_token);
    setUser(res.user);
  }

  function logout() {
    setStoredToken(null);
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, authConfig, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
