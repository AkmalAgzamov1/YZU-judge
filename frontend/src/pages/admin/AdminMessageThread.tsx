import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { adminApi, ApiError, type AdminThread } from "../../api/client";
import Message from "../../components/Message";
import MessageThread from "../../components/MessageThread";
import { buttonSecondary } from "../../components/ui";
import { refreshUnreadMessages } from "../../lib/unreadMessages";
import AdminLayout from "./AdminLayout";

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; thread: AdminThread };

const POLL_MS = 20_000;

export default function AdminMessageThread() {
  const { userId } = useParams();
  const id = Number(userId);
  // Keyed by the user, so opening another conversation starts from loading.
  return <Conversation key={id} userId={id} />;
}

function Conversation({ userId }: { userId: number }) {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;

    function load() {
      return adminApi.thread(userId).then((thread) => {
        if (cancelled) return;
        setState({ kind: "ready", thread });
        if (thread.messages.some((message) => !message.from_admin && !message.read_at)) {
          void adminApi.markThreadRead(userId).then(refreshUnreadMessages, () => {});
        }
      });
    }

    load().catch((error: unknown) => {
      if (!cancelled) {
        setState({ kind: "error", message: error instanceof ApiError ? error.message : "The conversation could not be loaded." });
      }
    });

    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") load().catch(() => {});
    }, POLL_MS);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [userId, attempt]);

  async function send(body: string) {
    const message = await adminApi.sendMessage(userId, body);
    setState((current) =>
      current.kind === "ready"
        ? { ...current, thread: { ...current.thread, messages: [...current.thread.messages, message] } }
        : current,
    );
  }

  const thread = state.kind === "ready" ? state.thread : null;

  return (
    <AdminLayout
      title={thread ? thread.username : "Conversation"}
      description={thread ? `${thread.email} · they see your message under Messages in their menu and can reply there.` : undefined}
      actions={
        <>
          <Link to="/admin/messages" className={buttonSecondary}>
            All messages
          </Link>
          {thread && (
            <Link to={`/admin/submissions?user=${thread.user_id}`} className={buttonSecondary}>
              Their submissions
            </Link>
          )}
        </>
      }
    >
      {state.kind === "loading" && (
        <div aria-busy="true" aria-label="Loading the conversation" className="flex max-w-3xl animate-pulse flex-col gap-4">
          <div className="h-16 w-2/3 rounded-2xl bg-ink-1" />
          <div className="h-16 w-1/2 self-end rounded-2xl bg-ink-1" />
          <div className="h-28 rounded-xl bg-ink-1" />
        </div>
      )}

      {state.kind === "error" && (
        <Message
          title="The conversation could not be loaded"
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

      {thread && (
        <div className="max-w-3xl">
          <MessageThread
            messages={thread.messages.map((message) => ({
              ...message,
              mine: message.from_admin,
              author: message.from_admin ? (message.sender_name ?? "Admin") : thread.username,
            }))}
            emptyText={`No messages with ${thread.username} yet. Write the first one below: until you do, they cannot write to you.`}
            placeholder={`Write to ${thread.username}…`}
            onSend={send}
          />
        </div>
      )}
    </AdminLayout>
  );
}
