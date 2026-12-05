import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { adminApi, ApiError, type AdminUser } from "../../api/client";
import Message from "../../components/Message";
import { buttonSecondary, focusRing } from "../../components/ui";
import { formatDateTime, formatRelative } from "../../lib/format";
import AdminLayout from "./AdminLayout";

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; users: AdminUser[] };

const columns = "md:grid-cols-[1fr_120px_96px_80px_128px]";

type SortKey = "joined" | "submissions" | "solved" | "last";
type SortDir = "asc" | "desc";

const sortLabels: Record<SortKey, string> = {
  joined: "Joined",
  submissions: "Submissions",
  solved: "Solved",
  last: "Last submit",
};

function isSortKey(value: string | null): value is SortKey {
  return value === "joined" || value === "submissions" || value === "solved" || value === "last";
}

function time(value: string | null | undefined): number {
  return value ? new Date(value).getTime() : 0;
}

// Numbers first: most solved, most submissions or most recent on top. Ties fall back to the other count.
function compareUsers(a: AdminUser, b: AdminUser, key: SortKey): number {
  switch (key) {
    case "joined":
      return time(a.created_at) - time(b.created_at) || a.id - b.id;
    case "submissions":
      return a.submissions - b.submissions || a.solved - b.solved;
    case "solved":
      return a.solved - b.solved || a.submissions - b.submissions;
    case "last":
      return time(a.last_submission_at) - time(b.last_submission_at);
  }
}

function SortButton({
  sortKey,
  active,
  dir,
  align,
  onSort,
}: {
  sortKey: SortKey;
  active: boolean;
  dir: SortDir;
  align: "left" | "right";
  onSort: (key: SortKey) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onSort(sortKey)}
      aria-label={`Sort by ${sortLabels[sortKey].toLowerCase()}${active ? `, now ${dir === "desc" ? "descending" : "ascending"}` : ""}`}
      className={`inline-flex items-center gap-1 rounded transition duration-300 ease-soft hover:text-white ${
        align === "right" ? "justify-self-end" : "justify-self-start"
      } ${active ? "text-white" : ""} ${focusRing}`}
    >
      {sortLabels[sortKey]}
      <span aria-hidden="true" className={active ? "" : "invisible"}>
        {dir === "desc" ? "↓" : "↑"}
      </span>
    </button>
  );
}

export default function AdminUsers() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [verifyingId, setVerifyingId] = useState<number | null>(null);
  const [verifyError, setVerifyError] = useState("");
  const [params, setParams] = useSearchParams();

  const sortParam = params.get("sort");
  const sortKey: SortKey = isSortKey(sortParam) ? sortParam : "joined";
  const sortDir: SortDir = params.get("dir") === "asc" || params.get("dir") === "desc"
    ? (params.get("dir") as SortDir)
    : sortKey === "joined"
      ? "asc"
      : "desc";

  function sortBy(key: SortKey) {
    // A second click on the same column flips the order; a new column starts with the biggest on top.
    const dir: SortDir = key === sortKey ? (sortDir === "desc" ? "asc" : "desc") : key === "joined" ? "asc" : "desc";
    const next = new URLSearchParams(params);
    if (key === "joined" && dir === "asc") {
      next.delete("sort");
      next.delete("dir");
    } else {
      next.set("sort", key);
      next.set("dir", dir);
    }
    setParams(next, { replace: true });
  }

  async function verify(id: number) {
    setVerifyingId(id);
    setVerifyError("");

    try {
      await adminApi.verifyUser(id);
      setState((current) =>
        current.kind === "ready"
          ? { ...current, users: current.users.map((user) => (user.id === id ? { ...user, email_verified: true } : user)) }
          : current,
      );
    } catch (error) {
      setVerifyError(error instanceof ApiError ? error.message : "The user could not be verified.");
    } finally {
      setVerifyingId(null);
    }
  }

  useEffect(() => {
    let cancelled = false;

    adminApi.users().then(
      (users) => {
        if (!cancelled) setState({ kind: "ready", users });
      },
      (error: unknown) => {
        if (!cancelled) {
          setState({ kind: "error", message: error instanceof ApiError ? error.message : "Users could not be loaded." });
        }
      },
    );

    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const totalSubmissions = state.kind === "ready" ? state.users.reduce((sum, user) => sum + user.submissions, 0) : 0;

  const sortedUsers = useMemo(() => {
    if (state.kind !== "ready") return [];
    const sign = sortDir === "desc" ? -1 : 1;
    return [...state.users].sort((a, b) => sign * compareUsers(a, b, sortKey));
  }, [state, sortKey, sortDir]);

  return (
    <AdminLayout
      title="Users"
      description={
        state.kind === "ready"
          ? `${state.users.length} ${state.users.length === 1 ? "account" : "accounts"}, ${totalSubmissions} ${totalSubmissions === 1 ? "submission" : "submissions"} in total. Open a user to see their submissions.`
          : "Everyone with an account, and how much they practice."
      }
    >
      {state.kind === "loading" && (
        <div aria-busy="true" aria-label="Loading users" className="flex animate-pulse flex-col gap-2">
          {Array.from({ length: 4 }, (_, index) => (
            <div key={index} className="h-14 rounded-lg bg-ink-1" />
          ))}
        </div>
      )}

      {state.kind === "error" && (
        <Message
          title="Users could not be loaded"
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

      {state.kind === "ready" && state.users.length === 0 && (
        <Message title="No accounts yet" body="Users show up here as soon as they register." />
      )}

      {state.kind === "ready" && state.users.some((user) => !user.email_verified) && (
        <section aria-labelledby="unverified-heading" className="mb-12">
          <h2 id="unverified-heading" className="font-mono text-xs text-neutral-500">
            Waiting for email verification
          </h2>
          <p className="mt-2 text-sm text-neutral-400">
            They cannot sign in yet and are deleted a day after signing up. Verify one by hand only if you know the
            email is theirs, for example when the code never arrives.
          </p>
          <ul className="mt-4 divide-y divide-white/10 border-y border-white/10">
            {state.users
              .filter((user) => !user.email_verified)
              .map((user) => (
                <li key={user.id} className="flex items-center justify-between gap-4 px-3 py-3">
                  <span className="min-w-0">
                    <span className="block truncate text-base font-medium text-white">{user.username}</span>
                    <span className="block truncate text-sm text-neutral-500">
                      {user.email}
                      {user.created_at && ` · signed up ${formatRelative(user.created_at)}`}
                    </span>
                  </span>
                  <button
                    type="button"
                    disabled={verifyingId === user.id}
                    onClick={() => void verify(user.id)}
                    className={buttonSecondary}
                  >
                    {verifyingId === user.id ? "Verifying…" : "Mark verified"}
                  </button>
                </li>
              ))}
          </ul>
          {verifyError && (
            <p role="alert" className="mt-3 text-sm text-red-300">
              {verifyError}
            </p>
          )}
        </section>
      )}

      {state.kind === "ready" && state.users.length > 0 && (
        <>
          <label className="mb-3 flex items-center gap-2 px-3 font-mono text-xs text-neutral-500 md:hidden">
            Sort by
            <select
              value={`${sortKey}:${sortDir}`}
              onChange={(event) => {
                const [key, dir] = event.target.value.split(":") as [SortKey, SortDir];
                const next = new URLSearchParams(params);
                next.set("sort", key);
                next.set("dir", dir);
                setParams(next, { replace: true });
              }}
              className={`rounded border border-white/10 bg-ink-2 px-2 py-1 text-sm text-white ${focusRing}`}
            >
              <option value="joined:asc">Joined, oldest first</option>
              <option value="joined:desc">Joined, newest first</option>
              <option value="submissions:desc">Most submissions</option>
              <option value="solved:desc">Most solved</option>
              <option value="last:desc">Last submit, recent first</option>
            </select>
          </label>
          <div className={`hidden gap-4 px-3 pb-3 font-mono text-xs text-neutral-500 md:grid ${columns}`}>
            <span>User</span>
            <SortButton sortKey="joined" active={sortKey === "joined"} dir={sortDir} align="left" onSort={sortBy} />
            <SortButton sortKey="submissions" active={sortKey === "submissions"} dir={sortDir} align="right" onSort={sortBy} />
            <SortButton sortKey="solved" active={sortKey === "solved"} dir={sortDir} align="right" onSort={sortBy} />
            <SortButton sortKey="last" active={sortKey === "last"} dir={sortDir} align="right" onSort={sortBy} />
          </div>
          <ul className="divide-y divide-white/10 border-y border-white/10">
            {sortedUsers.map((user) => (
              <li key={user.id}>
                <Link
                  to={`/admin/submissions?user=${user.id}`}
                  className={`grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 rounded-lg px-3 py-4 transition duration-300 ease-soft hover:bg-ink-1 ${columns} ${focusRing}`}
                >
                  <span className="min-w-0">
                    <span className="flex items-center gap-2">
                      <span className="truncate text-base font-medium text-white">{user.username}</span>
                      {user.is_admin && (
                        <span className="rounded border border-white/10 px-1 font-mono text-xs text-neutral-400">admin</span>
                      )}
                      {!user.email_verified && (
                        <span className="rounded border border-yzu-yellow/40 px-1 font-mono text-xs text-yzu-yellow">unverified</span>
                      )}
                    </span>
                    <span className="block truncate text-sm text-neutral-500">{user.email}</span>
                  </span>
                  <span className="hidden font-mono text-sm text-neutral-400 md:block">
                    {user.created_at ? formatDateTime(user.created_at).split(",").slice(0, 2).join(",") : "—"}
                  </span>
                  <span className="row-start-1 text-right font-mono text-sm text-neutral-300 md:row-start-auto">
                    {user.submissions}
                    <span className="text-neutral-500 md:hidden"> submits</span>
                  </span>
                  <span className="hidden text-right font-mono text-sm text-emerald-400 md:block">{user.solved}</span>
                  <span
                    className="col-span-2 font-mono text-xs text-neutral-500 md:col-span-1 md:text-right md:text-sm"
                    title={user.last_submission_at ? formatDateTime(user.last_submission_at) : undefined}
                  >
                    {user.last_submission_at ? formatRelative(user.last_submission_at) : "never"}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </AdminLayout>
  );
}
