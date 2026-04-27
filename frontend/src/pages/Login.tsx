import { useState, FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

function ShieldLockIcon() {
  return (
    <svg width="44" height="44" viewBox="0 0 24 24" fill="none">
      <path
        d="M12 2L4 6v6c0 5.5 3.8 10.7 8 12 4.2-1.3 8-6.5 8-12V6L12 2z"
        fill="rgba(34,211,238,0.12)"
        stroke="#22d3ee"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <rect
        x="9"
        y="11"
        width="6"
        height="5"
        rx="1"
        fill="#22d3ee"
        fillOpacity="0.85"
      />
      <path
        d="M10 11V9a2 2 0 014 0v2"
        stroke="#22d3ee"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

function Spinner() {
  return (
    <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="3"
        strokeOpacity="0.25"
      />
      <path
        d="M12 2a10 10 0 0110 10"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function Login() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await signIn(username, password);
      navigate("/");
    } catch {
      setError("Invalid username or password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-base flex items-center justify-center relative overflow-hidden">
      {/* Ambient glow blobs */}
      <div className="absolute inset-0 pointer-events-none" aria-hidden>
        <div
          className="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[350px] rounded-full"
          style={{
            background:
              "radial-gradient(ellipse, rgba(34,211,238,0.06) 0%, transparent 70%)",
          }}
        />
        <div
          className="absolute bottom-1/4 left-1/4 w-[300px] h-[250px] rounded-full"
          style={{
            background:
              "radial-gradient(ellipse, rgba(255,51,85,0.05) 0%, transparent 70%)",
          }}
        />
      </div>

      {/* Grid texture */}
      <div className="absolute inset-0 grid-texture pointer-events-none" />

      <div className="relative w-full max-w-sm mx-4 animate-fade-up">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center mb-4">
            <ShieldLockIcon />
          </div>
          <h1 className="text-lg font-semibold tracking-widest text-content-primary uppercase">
            Credential<span className="text-accent">Detector</span>
          </h1>
          <p className="text-sm text-content-muted mt-1">
            Sign in to your account
          </p>
        </div>

        {/* Card */}
        <div className="bg-surface border border-edge rounded-xl p-6 shadow-card">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-content-secondary uppercase tracking-wider">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoFocus
                className="w-full bg-base border border-edge rounded-lg px-3 py-2.5 text-sm text-content-primary placeholder:text-content-muted focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/20 transition-colors"
                placeholder="your username"
              />
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-content-secondary uppercase tracking-wider">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full bg-base border border-edge rounded-lg px-3 py-2.5 text-sm text-content-primary placeholder:text-content-muted focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/20 transition-colors"
                placeholder="••••••••"
              />
            </div>

            {error && (
              <div className="flex items-center gap-2 bg-sev-high/10 border border-sev-high/30 rounded-lg px-3 py-2.5">
                <span className="text-sev-high text-xs shrink-0">✕</span>
                <p className="text-sm text-sev-high">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full mt-2 bg-accent text-base py-2.5 rounded-lg text-sm font-semibold hover:bg-accent/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all active:scale-[0.98]"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <Spinner />
                  Signing in…
                </span>
              ) : (
                "Sign in"
              )}
            </button>
          </form>
        </div>

        <p className="text-center text-xs text-content-muted mt-6">
          Two-stage credential scanner · regex + LLM
        </p>
      </div>
    </div>
  );
}
