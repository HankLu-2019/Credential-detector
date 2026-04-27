import { Link, useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

function ShieldIcon({ className }: { className?: string }) {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      className={className}
    >
      <path
        d="M12 2L4 6v6c0 5.5 3.8 10.7 8 12 4.2-1.3 8-6.5 8-12V6L12 2z"
        fill="currentColor"
        fillOpacity="0.15"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="M9 12l2 2 4-4"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Navbar() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  function handleSignOut() {
    signOut();
    navigate("/login");
  }

  const isActive = (path: string) => location.pathname === path;

  if (location.pathname === "/login") return null;

  return (
    <nav className="bg-surface border-b border-edge sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
        <div className="flex items-center gap-8">
          <Link to="/" className="flex items-center gap-2 group">
            <ShieldIcon className="text-accent" />
            <span className="text-sm font-semibold tracking-wider text-content-primary">
              CREDENTIAL
              <span className="text-accent">DETECTOR</span>
            </span>
          </Link>

          {user && (
            <div className="flex items-center gap-0.5">
              <Link
                to="/"
                className={`text-sm px-3 py-1.5 rounded-md transition-colors ${
                  isActive("/")
                    ? "text-content-primary bg-raised"
                    : "text-content-secondary hover:text-content-primary hover:bg-raised"
                }`}
              >
                Dashboard
              </Link>
              {user.role === "security_team" && (
                <>
                  <Link
                    to="/review"
                    className={`text-sm px-3 py-1.5 rounded-md transition-colors ${
                      isActive("/review")
                        ? "text-content-primary bg-raised"
                        : "text-content-secondary hover:text-content-primary hover:bg-raised"
                    }`}
                  >
                    Review Queue
                  </Link>
                  <Link
                    to="/history"
                    className={`text-sm px-3 py-1.5 rounded-md transition-colors ${
                      isActive("/history")
                        ? "text-content-primary bg-raised"
                        : "text-content-secondary hover:text-content-primary hover:bg-raised"
                    }`}
                  >
                    History
                  </Link>
                </>
              )}
            </div>
          )}
        </div>

        {user && (
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-full bg-accent/10 border border-accent/30 flex items-center justify-center text-accent text-xs font-bold uppercase">
                {user.username[0]}
              </div>
              <div className="hidden sm:block text-sm">
                <span className="text-content-primary">{user.username}</span>
                <span className="ml-2 text-xs text-content-muted bg-raised px-1.5 py-0.5 rounded border border-edge">
                  {user.role.replace("_", " ")}
                </span>
              </div>
            </div>
            <button
              onClick={handleSignOut}
              className="text-xs text-content-muted hover:text-sev-high transition-colors px-2 py-1 rounded hover:bg-sev-high/10"
            >
              Sign out
            </button>
          </div>
        )}
      </div>
    </nav>
  );
}
