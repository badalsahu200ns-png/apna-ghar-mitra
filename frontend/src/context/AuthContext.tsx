import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, setApiAuthHandlers, type AuthConfig, type AuthLoginResponse } from "../services/api";

export interface AuthUser {
  username: string;
  full_name: string;
  role: string;
  is_demo: boolean;
}

interface AuthContextValue {
  user: AuthUser | null;
  token: string | null;
  authConfig: AuthConfig;
  isLoading: boolean;
  isAuthenticated: boolean;
  sessionMessage: string | null;
  login: (username: string, password: string) => Promise<AuthLoginResponse>;
  register: (payload: {
    username: string;
    password: string;
    full_name: string;
    email?: string;
    business_name?: string;
  }) => Promise<AuthLoginResponse>;
  setupAdmin: (payload: {
    username: string;
    password: string;
    full_name: string;
    email?: string;
    business_name?: string;
  }) => Promise<AuthLoginResponse>;
  loginDemo: () => Promise<AuthLoginResponse>;
  logout: (reason?: string) => void;
  clearSessionMessage: () => void;
}

const TOKEN_KEY = "agm_access_token";
const USER_KEY = "agm_auth_user";

const safeGet = (key: string): string | null => {
  try {
    return typeof window !== "undefined" && window.sessionStorage ? window.sessionStorage.getItem(key) : null;
  } catch {
    return null;
  }
};

const safeSet = (key: string, val: string | null) => {
  try {
    if (typeof window !== "undefined" && window.sessionStorage) {
      if (val === null) window.sessionStorage.removeItem(key);
      else window.sessionStorage.setItem(key, val);
    }
  } catch {
    // ignore storage errors
  }
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({
  children,
  initialUser = null,
  initialToken = null,
}: {
  children: React.ReactNode;
  initialUser?: AuthUser | null;
  initialToken?: string | null;
}) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(() => initialToken ?? safeGet(TOKEN_KEY));
  const tokenRef = useRef<string | null>(token);
  const [user, setUser] = useState<AuthUser | null>(() => {
    if (initialUser) return initialUser;
    const raw = safeGet(USER_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as AuthUser;
    } catch {
      return null;
    }
  });
  const [authConfig, setAuthConfig] = useState<AuthConfig>({
    auth_required: true,
    demo_mode: false,
    app_env: "production",
    allow_registration: false,
  });
  const [isLoading, setIsLoading] = useState<boolean>(!initialUser);
  const [sessionMessage, setSessionMessage] = useState<string | null>(null);

  const persistSession = useCallback((res: AuthLoginResponse) => {
    const authUser: AuthUser = {
      username: res.username,
      full_name: res.full_name,
      role: res.role,
      is_demo: res.is_demo,
    };
    tokenRef.current = res.access_token;
    setToken(res.access_token);
    setUser(authUser);
    setSessionMessage(null);
    safeSet(TOKEN_KEY, res.access_token);
    safeSet(USER_KEY, JSON.stringify(authUser));
  }, []);

  const logout = useCallback(
    (reason?: string) => {
      tokenRef.current = null;
      setToken(null);
      setUser(null);
      safeSet(TOKEN_KEY, null);
      safeSet(USER_KEY, null);
      queryClient.clear();
      if (reason) {
        setSessionMessage(reason);
      }
    },
    [queryClient]
  );

  const handleUnauthorized = useCallback(() => {
    logout("Your session has expired or is unauthorized. Please sign in again.");
  }, [logout]);

  // Bind synchronous ref getter immediately so child queries on post-login mount always read the new token
  setApiAuthHandlers(() => tokenRef.current, handleUnauthorized);

  useEffect(() => {
    if (initialUser) {
      setIsLoading(false);
      return;
    }
    let mounted = true;
    const bootstrap = async () => {
      try {
        const cfg = await api.getAuthConfig();
        if (mounted) setAuthConfig(cfg);
        if (token) {
          const me = await api.getCurrentUser();
          if (mounted) {
            setUser({
              username: me.username,
              full_name: me.full_name,
              role: me.role || "consultant",
              is_demo: me.is_demo,
            });
          }
        }
      } catch {
        if (mounted && token) {
          logout("Your previous session expired. Please sign in again.");
        }
      } finally {
        if (mounted) setIsLoading(false);
      }
    };
    void bootstrap();
    return () => {
      mounted = false;
    };
  }, []);

  const login = useCallback(
    async (username: string, password: string) => {
      const res = await api.login({ username, password });
      persistSession(res);
      return res;
    },
    [persistSession]
  );

  const register = useCallback(
    async (payload: {
      username: string;
      password: string;
      full_name: string;
      email?: string;
      business_name?: string;
    }) => {
      const res = await api.register(payload);
      persistSession(res);
      return res;
    },
    [persistSession]
  );

  const setupAdmin = useCallback(
    async (payload: {
      username: string;
      password: string;
      full_name: string;
      email?: string;
      business_name?: string;
    }) => {
      const res = await api.setupAdmin(payload);
      persistSession(res);
      return res;
    },
    [persistSession]
  );

  const loginDemo = useCallback(async () => {
    const res = await api.startDemoSession();
    persistSession(res);
    return res;
  }, [persistSession]);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        authConfig,
        isLoading,
        isAuthenticated: Boolean(user && token),
        sessionMessage,
        login,
        register,
        setupAdmin,
        loginDemo,
        logout,
        clearSessionMessage: () => setSessionMessage(null),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
