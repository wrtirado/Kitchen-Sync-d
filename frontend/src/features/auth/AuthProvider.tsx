import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchMe, logoutRequest } from "../../api/auth";
import { ApiError } from "../../api/client";
import type { Household, User } from "../../types/api";
import {
  clearAccessToken,
  getAccessToken,
  setAccessToken,
} from "../../utils/auth-storage";

type AuthContextValue = {
  token: string | null;
  user: User | null;
  household: Household | null;
  isAuthenticated: boolean;
  isHydrating: boolean;
  setSession: (token: string) => void;
  clearSession: () => void;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(() => getAccessToken());

  const meQuery = useQuery({
    queryKey: ["auth", "me", token],
    enabled: Boolean(token),
    queryFn: ({ signal }) => fetchMe(token!, signal),
    retry: false,
  });

  const clearSession = useCallback(() => {
    clearAccessToken();
    setToken(null);
    queryClient.removeQueries({ queryKey: ["auth"] });
  }, [queryClient]);

  useEffect(() => {
    if (meQuery.error instanceof ApiError && meQuery.error.status === 401 && token) {
      clearSession();
    }
  }, [meQuery.error, token, clearSession]);

  const setSession = useCallback(
    (nextToken: string) => {
      setAccessToken(nextToken);
      setToken(nextToken);
      void queryClient.invalidateQueries({ queryKey: ["auth", "me"] });
    },
    [queryClient],
  );

  const logout = useCallback(async () => {
    try {
      await logoutRequest(token);
    } catch {
      // Always clear local session even if the API call fails.
    } finally {
      clearSession();
    }
  }, [clearSession, token]);

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      user: meQuery.data?.user ?? null,
      household: meQuery.data?.household ?? null,
      isAuthenticated: Boolean(token),
      isHydrating: Boolean(token) && meQuery.isPending,
      setSession,
      clearSession,
      logout,
    }),
    [
      token,
      meQuery.data?.user,
      meQuery.data?.household,
      meQuery.isPending,
      setSession,
      clearSession,
      logout,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
