import { useEffect, useSyncExternalStore } from "react";
import { adminApi, messagesApi } from "../api/client";

// How many messages wait for the signed in user: from the team for a student, and
// from students for an admin. One poll serves every badge on the page.

export interface UnreadCounts {
  mine: number;
  // Only counted for admins; 0 for everyone else.
  admin: number;
  // Whether the team has written to this user: only then do they see Messages and can reply.
  open: boolean;
}

const POLL_MS = 60_000;
const EMPTY: UnreadCounts = { mine: 0, admin: 0, open: false };

let counts: UnreadCounts = EMPTY;
let isAdmin = false;
let timer: number | undefined;
const listeners = new Set<() => void>();

function emit(next: UnreadCounts) {
  if (next.mine === counts.mine && next.admin === counts.admin && next.open === counts.open) return;
  counts = next;
  listeners.forEach((listener) => listener());
}

async function refresh() {
  if (document.visibilityState === "hidden") return;
  try {
    const [mine, admin] = await Promise.all([
      messagesApi.unread(),
      isAdmin ? adminApi.unreadMessages() : Promise.resolve({ count: 0 }),
    ]);
    emit({ mine: mine.count, admin: admin.count, open: mine.open });
  } catch {
    // A badge is not worth an error; the next poll tries again.
  }
}

// Call after reading or sending, so the badges catch up without waiting for the poll.
export function refreshUnreadMessages() {
  void refresh();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  if (listeners.size === 1) {
    void refresh();
    timer = window.setInterval(() => void refresh(), POLL_MS);
    document.addEventListener("visibilitychange", refresh);
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", refresh);
    }
  };
}

const noSubscription = () => () => {};

// signedIn false (a visitor) keeps every count at 0 and makes no requests.
export function useUnreadMessages(signedIn: boolean, admin: boolean): UnreadCounts {
  useEffect(() => {
    if (signedIn && admin !== isAdmin) {
      isAdmin = admin;
      void refresh();
    }
    if (!signedIn) emit(EMPTY);
  }, [signedIn, admin]);

  return useSyncExternalStore(signedIn ? subscribe : noSubscription, () => (signedIn ? counts : EMPTY));
}
