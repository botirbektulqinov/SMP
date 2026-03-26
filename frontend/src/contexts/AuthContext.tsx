import { createContext, useContext, useState, type ReactNode } from "react";

import { api } from "../api/client";
import type { AuthResponse, User } from "../types";

interface RegisterPayload {
  name: string;
  email: string;
  password: string;
  role: "teacher" | "admin";
}

interface AuthContextValue {
  token: string | null;
  user: User | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const TOKEN_STORAGE_KEY = "spc_access_token";
const USER_STORAGE_KEY = "spc_user";

function readStoredToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function readStoredUser(): User | null {
  try {
    const raw = window.localStorage.getItem(USER_STORAGE_KEY);
    if (!raw) {
      return null;
    }
    return JSON.parse(raw) as User;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => readStoredToken());
  const [user, setUser] = useState<User | null>(() => readStoredUser());

  async function login(email: string, password: string) {
    const response = await api.post<AuthResponse>("/auth/login", { email, password });
    setToken(response.data.access_token);
    setUser(response.data.user);
    window.localStorage.setItem(TOKEN_STORAGE_KEY, response.data.access_token);
    window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(response.data.user));
  }

  async function register(payload: RegisterPayload) {
    await api.post("/auth/register", payload);
    await login(payload.email, payload.password);
  }

  function logout() {
    setToken(null);
    setUser(null);
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    window.localStorage.removeItem(USER_STORAGE_KEY);
  }

  const value: AuthContextValue = {
    token,
    user,
    isAuthenticated: Boolean(token && user),
    login,
    register,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider.");
  }
  return context;
}
