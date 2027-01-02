"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { API_BASE_URL, ApiError, apiFetch, FamilyRelationship, User } from "@/lib/api";

type LiveStatus = "connecting" | "live" | "polling" | "offline";

type FamilyContextValue = {
  user: User | null;
  token: string | null;
  loading: boolean;
  relationships: FamilyRelationship[];
  activeMotherId: string | null;
  activeMotherName: string | null;
  activeMotherTimezone: string;
  setActiveMotherId: (id: string) => void;
  liveStatus: LiveStatus;
  lastEventTick: number;
  lastUpdated: string | null;
  refreshFamilies: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  demoLogin: () => Promise<void>;
  register: (payload: {
    display_name: string;
    email: string;
    password: string;
    role: "son" | "daughter";
    timezone: string;
  }) => Promise<void>;
  updateProfile: (payload: {
    display_name?: string;
    role?: "son" | "daughter";
    timezone?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
};

const FamilyContext = createContext<FamilyContextValue | null>(null);
const TOKEN_KEY = "sakhie_auth_token";
const ACTIVE_MOTHER_KEY = "sakhie_active_mother_id";

function pickMostRecentAccepted(fams: FamilyRelationship[]): FamilyRelationship | undefined {
  return [...fams]
    .filter((r) => r.status === "accepted")
    .sort((a, b) => {
      const ta = a.mother_last_active_at ? new Date(a.mother_last_active_at).getTime() : 0;
      const tb = b.mother_last_active_at ? new Date(b.mother_last_active_at).getTime() : 0;
      return tb - ta;
    })[0];
}

export function FamilyProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [relationships, setRelationships] = useState<FamilyRelationship[]>([]);
  const [activeMotherId, setActiveMotherId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [liveStatus, setLiveStatus] = useState<LiveStatus>("offline");
  const [lastEventTick, setLastEventTick] = useState(0);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  const loadSession = useCallback(async (authToken: string) => {
    const me = await apiFetch<User>("/api/v1/auth/me", {}, authToken);
    setUser(me);
    const fams = await apiFetch<FamilyRelationship[]>("/api/v1/families", {}, authToken);
    setRelationships(fams);
    if (me.role === "mother") {
      setActiveMotherId(me.id);
    } else {
      const acceptedList = fams.filter((r) => r.status === "accepted");
      const savedId = typeof window !== "undefined" ? window.localStorage.getItem(ACTIVE_MOTHER_KEY) : null;
      const savedValid = savedId && acceptedList.some((r) => r.mother_id === savedId);
      const best = savedValid ? savedId : pickMostRecentAccepted(fams)?.mother_id || null;
      setActiveMotherId(best);
      if (typeof window !== "undefined" && best) {
        window.localStorage.setItem(ACTIVE_MOTHER_KEY, best);
      }
    }
    setLastUpdated(new Date().toISOString());
  }, []);

  useEffect(() => {
    const id = setTimeout(() => {
      const saved = typeof window !== "undefined" ? window.localStorage.getItem(TOKEN_KEY) : null;
      if (!saved) {
        setLoading(false);
        return;
      }
      setToken(saved);
      loadSession(saved)
        .catch(() => {
          window.localStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        })
        .finally(() => setLoading(false));
    }, 0);
    return () => clearTimeout(id);
  }, [loadSession]);

  const refreshFamilies = useCallback(async () => {
    if (!token) return;
    const fams = await apiFetch<FamilyRelationship[]>("/api/v1/families", {}, token);
    setRelationships(fams);
    if (user && (user.role === "son" || user.role === "daughter")) {
      const acceptedList = fams.filter((r) => r.status === "accepted");
      setActiveMotherId((prev) => {
        if (prev && acceptedList.some((r) => r.mother_id === prev)) return prev;
        const best = pickMostRecentAccepted(fams)?.mother_id || null;
        if (typeof window !== "undefined") {
          if (best) window.localStorage.setItem(ACTIVE_MOTHER_KEY, best);
          else window.localStorage.removeItem(ACTIVE_MOTHER_KEY);
        }
        return best;
      });
    }
    setLastUpdated(new Date().toISOString());
  }, [token, user]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await apiFetch<{ access_token: string }>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      window.localStorage.setItem(TOKEN_KEY, res.access_token);
      setToken(res.access_token);
      await loadSession(res.access_token);
    },
    [loadSession]
  );

  const demoLogin = useCallback(async () => {
    const res = await apiFetch<{ access_token: string }>("/api/v1/auth/demo-login", {
      method: "POST",
    });
    window.localStorage.setItem(TOKEN_KEY, res.access_token);
    setToken(res.access_token);
    await loadSession(res.access_token);
  }, [loadSession]);

  const register = useCallback(
    async (payload: {
      display_name: string;
      email: string;
      password: string;
      role: "son" | "daughter";
      timezone: string;
    }) => {
      const res = await apiFetch<{ access_token: string }>("/api/v1/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      window.localStorage.setItem(TOKEN_KEY, res.access_token);
      setToken(res.access_token);
      await loadSession(res.access_token);
    },
    [loadSession]
  );

  const updateProfile = useCallback(
    async (payload: {
      display_name?: string;
      role?: "son" | "daughter";
      timezone?: string;
    }) => {
      if (!token) return;
      const updated = await apiFetch<User>(
        "/api/v1/auth/me",
        {
          method: "PATCH",
          body: JSON.stringify(payload),
        },
        token
      );
      setUser(updated);
      setLastUpdated(new Date().toISOString());
    },
    [token]
  );

  const handleSetActiveMotherId = useCallback((id: string) => {
    setActiveMotherId(id);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(ACTIVE_MOTHER_KEY, id);
    }
  }, []);

  const logout = useCallback(async () => {
    if (token) {
      try {
        await apiFetch("/api/v1/auth/logout", { method: "POST" }, token);
      } catch (e) {
        if (!(e instanceof ApiError && e.status === 401)) {
          // ignore network error on logout
        }
      }
    }
    window.localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setRelationships([]);
    setActiveMotherId(null);
    setLiveStatus("offline");
  }, [token]);

  // Live SSE updates with polling fallback
  useEffect(() => {
    if (!token || !activeMotherId) {
      const off = setTimeout(() => setLiveStatus("offline"), 0);
      return () => clearTimeout(off);
    }

    let source: EventSource | null = null;
    let pollTimer: ReturnType<typeof setInterval> | null = null;

    const startPolling = () => {
      if (pollTimer) return;
      setLiveStatus("polling");
      pollTimer = setInterval(() => {
        setLastEventTick((t) => t + 1);
        setLastUpdated(new Date().toISOString());
      }, 15000);
    };

    const connTimer = setTimeout(() => setLiveStatus("connecting"), 0);
    try {
      source = new EventSource(
        `${API_BASE_URL}/api/v1/events/stream?mother_id=${encodeURIComponent(
          activeMotherId
        )}&token=${encodeURIComponent(token)}`
      );
      source.onopen = () => {
        setLiveStatus("live");
        if (pollTimer) {
          clearInterval(pollTimer);
          pollTimer = null;
        }
      };
      source.onmessage = () => {
        setLastEventTick((t) => t + 1);
        setLastUpdated(new Date().toISOString());
      };
      source.onerror = () => {
        startPolling();
      };
    } catch {
      startPolling();
    }

    return () => {
      clearTimeout(connTimer);
      source?.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [token, activeMotherId]);

  const activeRel = useMemo(
    () => relationships.find((r) => r.mother_id === activeMotherId),
    [relationships, activeMotherId]
  );

  const activeMotherName =
    user?.role === "mother" ? user.display_name : activeRel?.mother_name || null;
  const activeMotherTimezone =
    user?.role === "mother"
      ? user.timezone
      : activeRel?.mother_timezone || "Asia/Kolkata";

  return (
    <FamilyContext.Provider
      value={{
        user,
        token,
        loading,
        relationships,
        activeMotherId,
        activeMotherName,
        activeMotherTimezone,
        setActiveMotherId: handleSetActiveMotherId,
        liveStatus,
        lastEventTick,
        lastUpdated,
        refreshFamilies,
        login,
        demoLogin,
        register,
        updateProfile,
        logout,
      }}
    >
      {children}
    </FamilyContext.Provider>
  );
}

export function useFamily() {
  const ctx = useContext(FamilyContext);
  if (!ctx) throw new Error("useFamily must be used inside FamilyProvider");
  return ctx;
}
