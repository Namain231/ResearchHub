import { NavLink } from "react-router-dom";
import { FileText, History, LayoutDashboard, MessageSquare, Settings } from "lucide-react";

const LINKS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/documents", label: "Documents", icon: FileText, end: false },
  { to: "/chat", label: "Research Chat", icon: MessageSquare, end: false },
  { to: "/history", label: "Conversation History", icon: History, end: false },
  { to: "/settings", label: "Settings", icon: Settings, end: false },
];

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col">
      <div className="px-4 py-5">
        <p className="font-serif text-xl tracking-tight">ResearchHub</p>
        <p className="mt-1 text-xs text-muted">Private research, on this machine</p>
      </div>
      <nav aria-label="Primary" className="flex flex-1 flex-col gap-1 px-2">
        {LINKS.map((link) => {
          const Icon = link.icon;
          return (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              onClick={onNavigate}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-md px-3 py-2 text-sm ${
                  isActive ? "bg-accent text-accent-fg" : "hover:bg-canvas"
                }`
              }
            >
              <Icon size={16} aria-hidden="true" />
              {link.label}
            </NavLink>
          );
        })}
      </nav>
      <p className="px-4 py-4 text-xs leading-5 text-muted">
        Documents, embeddings, and answers stay local. No cloud model is called.
      </p>
    </div>
  );
}
