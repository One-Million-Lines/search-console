import React from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import {
  LayoutDashboard, FolderKanban, Settings, Search, Target, Boxes,
  FileText, Newspaper, Activity, Sparkles,
} from "lucide-react";

/** App shell with a sidebar. Shows project-scoped nav when a project id is in the URL. */
export default function Layout({ children }: { children: React.ReactNode }) {
  const { id } = useParams();
  const loc = useLocation();
  const pid = id ? Number(id) : null;

  const globalNav = [
    { to: "/", label: "Dashboard", icon: LayoutDashboard, exact: true },
    { to: "/projects", label: "Projects", icon: FolderKanban },
    { to: "/settings", label: "Settings", icon: Settings },
  ];
  const projectNav = pid
    ? [
        { to: `/projects/${pid}`, label: "Overview", icon: LayoutDashboard, exact: true },
        { to: `/projects/${pid}/queries`, label: "Queries", icon: Search },
        { to: `/projects/${pid}/opportunities`, label: "Opportunities", icon: Target },
        { to: `/projects/${pid}/clusters`, label: "Topic Clusters", icon: Boxes },
        { to: `/projects/${pid}/briefs`, label: "Briefs", icon: FileText },
        { to: `/projects/${pid}/articles`, label: "Articles", icon: Newspaper },
        { to: `/projects/${pid}/settings`, label: "Project Settings", icon: Settings },
      ]
    : [];

  const isActive = (to: string, exact?: boolean) =>
    exact ? loc.pathname === to : loc.pathname.startsWith(to);

  const NavLink = ({ to, label, icon: Icon, exact }: any) => (
    <Link
      to={to}
      className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
        isActive(to, exact) ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-100"
      }`}
    >
      <Icon className="w-4 h-4" />
      {label}
    </Link>
  );

  return (
    <div className="min-h-screen flex">
      <aside className="w-60 shrink-0 bg-white border-r border-slate-200 flex flex-col">
        <Link to="/" className="flex items-center gap-2 px-5 h-14 border-b border-slate-200">
          <Sparkles className="w-5 h-5 text-brand-600" />
          <span className="font-bold text-slate-900">OrganicLoop</span>
        </Link>
        <nav className="p-3 space-y-1">
          {globalNav.map((n) => <NavLink key={n.to} {...n} />)}
        </nav>
        {projectNav.length > 0 && (
          <>
            <div className="px-5 pt-3 pb-1 text-xs font-semibold uppercase text-slate-400">Project</div>
            <nav className="p-3 pt-0 space-y-1">
              {projectNav.map((n) => <NavLink key={n.to} {...n} />)}
            </nav>
          </>
        )}
        <div className="mt-auto p-4 text-xs text-slate-400 flex items-center gap-1">
          <Activity className="w-3 h-3" /> Local-first SEO engine
        </div>
      </aside>
      <main className="flex-1 min-w-0 overflow-x-hidden">
        <div className="max-w-6xl mx-auto px-6 py-8">{children}</div>
      </main>
    </div>
  );
}
