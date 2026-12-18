import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { adminApi, ApiError, type AdminThreadSummary, type AdminUser } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import Message from "../../components/Message";
import { buttonPrimarySmall, buttonSecondary, focusRing } from "../../components/ui";
import { formatDateTime, formatRelative } from "../../lib/format";
import AdminLayout from "./AdminLayout";

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; threads: AdminThreadSummary[] };

// Every conversation with a student, the latest activity first, and a way to start one.
export default function AdminMessages() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;

    adminApi.threads().then(
      (threads) => {
        if (!cancelled) setState({ kind: "ready", threads });
      },
      (error: unknown) => {
        if (!cancelled) {
          setState({ kind: "error", message: error instanceof ApiError ? error.message : "Messages could not be loaded." });
        }
      },
    );

    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const unread = state.kind === "ready" ? state.threads.reduce((sum, thread) => sum + thread.unread, 0) : 0;

  return (
    <AdminLayout
      title="Messages"
      description={
        state.kind === "ready" && state.threads.length > 0
          ? `${state.threads.length} ${state.threads.length === 1 ? "conversation" : "conversations"}${unread > 0 ? `, ${unread} unread` : ""}. Students can only reply after you write first.`
          : "Conversations with students. Only admins start one; the student can reply after that."
      }
    >
      <div className="mb-10 grid gap-8 md:grid-cols-2">
        <NewConversation />
        <MessageNameForm />
      </div>

      {state.kind === "loading" && (
        <div aria-busy="true" aria-label="Loading messages" className="flex animate-pulse flex-col gap-2">
          {Array.from({ length: 3 }, (_, index) => (
            <div key={index} className="h-16 rounded-lg bg-ink-1" />
          ))}
        </div>
      )}

      {state.kind === "error" && (
        <Message
          title="Messages could not be loaded"
          body={state.message}
          action={
            <button
              type="button"
              className={buttonSecondary}
              onClick={() => {
                setState({ kind: "loading" });
                setAttempt((value) => value + 1);
              }}
            >
              Try again
            </button>
          }
        />
      )}

      {state.kind === "ready" && state.threads.length === 0 && (
        <Message
          title="No messages yet"
          body="Start one above: find a user and write to them. Once you do, they see Messages in their menu and can reply."
        />
      )}

      {state.kind === "ready" && state.threads.length > 0 && (
        <ul className="divide-y divide-white/10 border-y border-white/10">
          {state.threads.map((thread) => (
            <li key={thread.user_id}>
              <Link
                to={`/admin/messages/${thread.user_id}`}
                className={`flex items-center gap-4 rounded-lg px-3 py-4 transition duration-300 ease-soft hover:bg-ink-1 ${focusRing}`}
              >
                <span className="min-w-0 flex-1">
                  <span className="flex items-center gap-2">
                    <span className={`truncate text-base ${thread.unread > 0 ? "font-semibold text-white" : "font-medium text-neutral-200"}`}>
                      {thread.username}
                    </span>
                    {thread.unread > 0 && (
                      <span className="rounded-full bg-yzu-yellow px-2 font-mono text-xs font-semibold text-black">
                        {thread.unread} new
                      </span>
                    )}
                  </span>
                  <span className={`block truncate text-sm ${thread.unread > 0 ? "text-neutral-300" : "text-neutral-500"}`}>
                    {thread.last_from_admin && <span className="text-neutral-500">You: </span>}
                    {thread.last_body}
                  </span>
                </span>
                <span className="shrink-0 font-mono text-xs text-neutral-500" title={formatDateTime(thread.last_at)}>
                  {formatRelative(thread.last_at)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </AdminLayout>
  );
}

// Pick any other user by name or email to write to them first.
function NewConversation() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [query, setQuery] = useState("");

  useEffect(() => {
    let cancelled = false;
    adminApi.users().then(
      (list) => {
        if (!cancelled) setUsers(list);
      },
      () => {
        if (!cancelled) setUsers([]);
      },
    );
    return () => {
      cancelled = true;
    };
  }, []);

  const matches = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle || !users) return [];
    // You cannot write to yourself, so you are never offered.
    return users
      .filter((user) => user.id !== me?.id)
      .filter((user) => user.username.toLowerCase().includes(needle) || user.email.toLowerCase().includes(needle))
      .slice(0, 6);
  }, [users, query, me?.id]);

  return (
    <div>
      <label htmlFor="new-conversation" className="block font-mono text-xs text-neutral-500">
        Write to a user
      </label>
      <input
        id="new-conversation"
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Search by username or email"
        autoComplete="off"
        className={`mt-2 w-full rounded-lg border border-white/10 bg-ink-1 px-3 py-2 text-base text-white placeholder:text-neutral-500 ${focusRing}`}
      />
      {query.trim() && (
        <ul className="mt-2 divide-y divide-white/10 rounded-lg border border-white/10 bg-ink-1">
          {users === null && <li className="px-3 py-2 text-sm text-neutral-500">Loading users…</li>}
          {users !== null && matches.length === 0 && <li className="px-3 py-2 text-sm text-neutral-500">No user matches.</li>}
          {matches.map((user) => (
            <li key={user.id}>
              <Link
                to={`/admin/messages/${user.id}`}
                className={`flex items-baseline justify-between gap-3 px-3 py-2 transition duration-300 ease-soft hover:bg-ink-2 ${focusRing}`}
              >
                <span className="truncate text-sm font-medium text-white">{user.username}</span>
                <span className="truncate font-mono text-xs text-neutral-500">
                  {user.solved} solved · {user.email}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const DEFAULT_NAME = "YZU Judge team";
const MAX_NAME_LENGTH = 40;

type NameState =
  | { kind: "loading" }
  | { kind: "ready"; saved: string; status: "idle" | "saving" | "saved" | "error"; error?: string };

// The name students see on your messages, such as "Aki Chan". Each admin has their own.
function MessageNameForm() {
  const [state, setState] = useState<NameState>({ kind: "loading" });
  const [draft, setDraft] = useState("");

  useEffect(() => {
    let cancelled = false;
    adminApi.messageName().then(
      ({ display_name }) => {
        if (cancelled) return;
        setDraft(display_name ?? "");
        setState({ kind: "ready", saved: display_name ?? "", status: "idle" });
      },
      () => {
        if (!cancelled) setState({ kind: "ready", saved: "", status: "error", error: "Your name could not be loaded." });
      },
    );
    return () => {
      cancelled = true;
    };
  }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (state.kind !== "ready") return;
    setState({ ...state, status: "saving", error: undefined });
    try {
      const { display_name } = await adminApi.setMessageName(draft);
      setDraft(display_name ?? "");
      setState({ kind: "ready", saved: display_name ?? "", status: "saved" });
    } catch (error) {
      setState({
        ...state,
        status: "error",
        error: error instanceof ApiError ? error.message : "Your name could not be saved.",
      });
    }
  }

  const changed = state.kind === "ready" && draft.trim() !== state.saved;

  return (
    <form onSubmit={(event) => void save(event)}>
      <label htmlFor="message-name" className="block font-mono text-xs text-neutral-500">
        Your name in messages
      </label>
      <div className="mt-2 flex gap-2">
        <input
          id="message-name"
          value={draft}
          onChange={(event) => {
            setDraft(event.target.value);
            if (state.kind === "ready" && state.status !== "idle") setState({ ...state, status: "idle", error: undefined });
          }}
          placeholder={DEFAULT_NAME}
          maxLength={MAX_NAME_LENGTH}
          disabled={state.kind === "loading"}
          autoComplete="off"
          className={`min-w-0 flex-1 rounded-lg border border-white/10 bg-ink-1 px-3 py-2 text-base text-white placeholder:text-neutral-500 disabled:opacity-50 ${focusRing}`}
        />
        <button
          type="submit"
          disabled={!changed || (state.kind === "ready" && state.status === "saving")}
          className={buttonPrimarySmall}
        >
          {state.kind === "ready" && state.status === "saving" ? "Saving…" : "Save"}
        </button>
      </div>
      <p className="mt-2 text-sm text-neutral-500" role={state.kind === "ready" && state.status === "error" ? "alert" : undefined}>
        {state.kind === "ready" && state.status === "error" ? (
          <span className="text-red-300">{state.error}</span>
        ) : state.kind === "ready" && state.status === "saved" ? (
          <span className="text-neutral-300">Saved. Students now see “{state.saved || DEFAULT_NAME}” on your messages.</span>
        ) : (
          <>Students see this on your messages, the old ones too. Leave it empty to show “{DEFAULT_NAME}”.</>
        )}
      </p>
    </form>
  );
}
