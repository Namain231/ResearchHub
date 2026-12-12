import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import { Menu, Moon, Sun } from "lucide-react";
import { Sidebar } from "./Sidebar";
import { useUiStore } from "../../stores/ui";
import { ensureCsrf, errorMessage } from "../../services/api";
import { Alert } from "../common/Alert";

export function AppShell() {
  const theme = useUiStore((state) => state.theme);
  const toggleTheme = useUiStore((state) => state.toggleTheme);
  const sidebarOpen = useUiStore((state) => state.sidebarOpen);
  const setSidebarOpen = useUiStore((state) => state.setSidebarOpen);
  const [startupError, setStartupError] = useState("");

  useEffect(() => {
    ensureCsrf().catch((error: unknown) => setStartupError(errorMessage(error)));
  }, []);

  return (
    <div className="min-h-screen md:grid md:grid-cols-[240px_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:bg-surface focus:px-3 focus:py-2">
        Skip to content
      </a>
      <aside className="hidden border-r border-line bg-surface md:block">
        <Sidebar />
      </aside>
      {sidebarOpen ? (
        <div className="fixed inset-0 z-30 md:hidden">
          <button className="absolute inset-0 bg-black/50" aria-label="Close menu" onClick={() => setSidebarOpen(false)} />
          <aside className="relative h-full w-64 bg-surface">
            <Sidebar onNavigate={() => setSidebarOpen(false)} />
          </aside>
        </div>
      ) : null}
      <div className="min-w-0">
        <header className="flex items-center justify-between border-b border-line px-4 py-3">
          <button type="button" className="btn-ghost md:hidden" onClick={() => setSidebarOpen(true)} aria-label="Open menu">
            <Menu size={18} />
          </button>
          <p className="text-sm text-muted">Local research workspace</p>
          <button type="button" className="btn-ghost" onClick={toggleTheme} aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}>
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            <span className="sr-only">{theme === "dark" ? "Light theme" : "Dark theme"}</span>
          </button>
        </header>
        <main id="main" className="mx-auto w-full max-w-6xl px-4 py-6">
          {startupError ? (
            <div className="mb-4">
              <Alert>Cannot reach the local API. Start the backend on 127.0.0.1:8000. {startupError}</Alert>
            </div>
          ) : null}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
