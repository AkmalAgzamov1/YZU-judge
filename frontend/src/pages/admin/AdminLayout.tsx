import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import AppShell from "../../components/AppShell";
import { useUnreadMessages } from "../../lib/unreadMessages";
import { focusRing } from "../../components/ui";

const tabClass = ({ isActive }: { isActive: boolean }) =>
  `shrink-0 whitespace-nowrap rounded px-3 py-1 text-sm font-medium transition duration-300 ease-soft ${focusRing} ${
    isActive ? "bg-ink-3 text-white" : "text-neutral-400 hover:text-white"
  }`;

interface AdminLayoutProps {
  title: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
}

export default function AdminLayout({ title, description, actions, children }: AdminLayoutProps) {
  const { user } = useAuth();
  const unread = useUnreadMessages(user != null, user?.is_admin ?? false).admin;

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl py-12">
        <nav aria-label="Admin sections" className="flex w-fit max-w-full overflow-x-auto rounded-lg border border-white/10 bg-ink-1 p-1 [scrollbar-width:none]">
          <NavLink to="/admin/problems" className={tabClass}>
            Problems
          </NavLink>
          <NavLink to="/admin/papers" className={tabClass}>
            CPE papers
          </NavLink>
          <NavLink to="/admin/users" className={tabClass}>
            Users
          </NavLink>
          <NavLink to="/admin/submissions" className={tabClass}>
            Submissions
          </NavLink>
          <NavLink to="/admin/messages" className={tabClass}>
            Messages
            {unread > 0 && (
              <span className="ml-1.5 rounded-full bg-yzu-yellow px-1.5 font-mono text-xs font-semibold text-black">
                <span className="sr-only">, </span>
                {unread}
                <span className="sr-only"> unread</span>
              </span>
            )}
          </NavLink>
        </nav>

        <div className="mt-8 flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
          <div className="min-w-0">
            <h1 className="truncate text-4xl font-semibold tracking-tight text-white">{title}</h1>
            {description && <p className="mt-2 text-base text-neutral-400">{description}</p>}
          </div>
          {actions && <div className="flex shrink-0 flex-wrap gap-3">{actions}</div>}
        </div>

        <div className="mt-8">{children}</div>
      </div>
    </AppShell>
  );
}
