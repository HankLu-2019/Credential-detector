import { createContext, useContext, useState, ReactNode } from "react";
import { login as apiLogin, getMe } from "../api/client";

interface User {
  id: string;
  username: string;
  role: string;
}

interface AuthCtx {
  user: User | null;
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const stored = localStorage.getItem("user");
    return stored ? JSON.parse(stored) : null;
  });

  async function signIn(username: string, password: string) {
    const { access_token } = await apiLogin(username, password);
    localStorage.setItem("token", access_token);
    const me = await getMe();
    localStorage.setItem("user", JSON.stringify(me));
    setUser(me);
  }

  function signOut() {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
