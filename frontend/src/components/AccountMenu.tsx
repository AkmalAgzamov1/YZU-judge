import { ChatCircleText, ClockCounterClockwise, GearSix, ShieldCheck, SignOut } from "@phosphor-icons/react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { useI18n } from "../i18n";
import type { UnreadCounts } from "../lib/unreadMessages";
import Avatar from "./Avatar";
import { focusRing } from "./ui";

const itemClass = `flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm text-neutral-300 transition duration-200 ease-soft hover:bg-ink-3 hover:text-white ${focusRing}`;

// The signed in user's avatar. Everything about "me" (my submissions, my account,
// admin, signing out) lives behind it, so the bar itself keeps only the main sections.
// A dot on the avatar says a message is waiting, from the team or (for admins) from a student.
export default function AccountMenu({ unread }: { unread: UnreadCounts }) {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuId = useId();

  // Close when the page changes, so the menu never stays open over the next page.
  const [lastPath, setLastPath] = useState(location.pathname);
  if (lastPath !== location.pathname) {
    setLastPath(location.pathname);
    setOpen(false);
  }

  useEffect(() => {
    if (!open) return;
    function closeOnOutside(event: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false);
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        triggerRef.current?.focus();
      }
    }
    document.addEventListener("mousedown", closeOnOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("mousedown", closeOnOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  if (!user) return null;

  const waiting = unread.mine + unread.admin;

  const item = (to: string, icon: ReactNode, label: string, count = 0) => (
    <Link to={to} className={itemClass}>
      {icon}
      {label}
      {count > 0 && (
        <span className="ml-auto rounded-full bg-yzu-yellow px-1.5 font-mono text-xs font-semibold text-black">
          <span className="sr-only">, </span>
          {count}
          <span className="sr-only"> {t("unread")}</span>
        </span>
      )}
    </Link>
  );

  return (
    <div ref={rootRef} className="relative">
      <button
        ref={triggerRef}
        type="button"
        aria-expanded={open}
        aria-controls={menuId}
        aria-label={waiting > 0 ? t("Your account, {count} unread messages", { count: waiting }) : t("Your account")}
        onClick={() => setOpen((value) => !value)}
        className={`flex h-10 items-center rounded-lg px-2 transition duration-300 ease-soft active:scale-[0.98] ${
          open ? "bg-white/10" : "hover:bg-white/10"
        } ${focusRing}`}
      >
        <span className="relative">
          <Avatar name={user.username} />
          {waiting > 0 && (
            <span
              aria-hidden="true"
              className="absolute -top-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-yzu-yellow ring-2 ring-ink-0"
            />
          )}
        </span>
      </button>

      {open && (
        <div
          id={menuId}
          className="absolute right-0 z-30 mt-2 w-60 rounded-xl border border-white/10 bg-ink-2 p-1 shadow-2xl"
        >
          <p className="truncate px-3 pt-2 pb-3 text-sm font-semibold text-white">{user.username}</p>
          <div className="flex flex-col gap-0.5 border-t border-white/10 pt-1">
            {item("/submissions", <ClockCounterClockwise size={18} aria-hidden="true" />, t("Submissions"))}
            {unread.open && item("/messages", <ChatCircleText size={18} aria-hidden="true" />, t("Messages"), unread.mine)}
            {item("/account", <GearSix size={18} aria-hidden="true" />, t("Your account"))}
            {user.is_admin &&
              item(unread.admin > 0 ? "/admin/messages" : "/admin", <ShieldCheck size={18} aria-hidden="true" />, t("Admin"), unread.admin)}
            <button
              type="button"
              onClick={() => {
                logout();
                navigate("/");
              }}
              className={itemClass}
            >
              <SignOut size={18} aria-hidden="true" />
              {t("Sign out")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
