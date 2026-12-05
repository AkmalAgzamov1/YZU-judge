import { useEffect, useState } from "react";
import { ApiError, messagesApi, type ChatMessage } from "../api/client";
import AppShell from "../components/AppShell";
import Message from "../components/Message";
import MessageThread from "../components/MessageThread";
import { buttonSecondary } from "../components/ui";
import { useI18n } from "../i18n";
import { tr } from "../i18n/translate";
import { refreshUnreadMessages } from "../lib/unreadMessages";

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; messages: ChatMessage[] };

// New answers show up while the page is open, without a reload.
const POLL_MS = 20_000;

export default function Messages() {
  const { t } = useI18n();
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;

    function load() {
      return messagesApi.list().then((messages) => {
        if (cancelled) return;
        setState({ kind: "ready", messages });
        if (messages.some((message) => message.from_admin && !message.read_at)) {
          void messagesApi.markRead().then(refreshUnreadMessages, () => {});
        }
      });
    }

    load().catch((error: unknown) => {
      if (!cancelled) {
        setState({ kind: "error", message: error instanceof ApiError ? error.message : tr("Messages could not be loaded.") });
      }
    });

    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") load().catch(() => {});
    }, POLL_MS);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [attempt]);

  async function send(body: string) {
    const message = await messagesApi.send(body);
    setState((current) => (current.kind === "ready" ? { ...current, messages: [...current.messages, message] } : current));
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl py-12">
        <h1 className="text-4xl font-semibold tracking-tight text-white">{t("Messages")}</h1>
        <p className="mt-2 text-base text-neutral-400">
          {t("Messages from the YZU Judge team. You can reply to them here.")}
        </p>

        <div className="mt-10">
          {state.kind === "loading" && (
            <div aria-busy="true" aria-label={t("Loading messages")} className="flex animate-pulse flex-col gap-4">
              <div className="h-16 w-2/3 rounded-2xl bg-ink-1" />
              <div className="h-16 w-1/2 self-end rounded-2xl bg-ink-1" />
              <div className="h-28 rounded-xl bg-ink-1" />
            </div>
          )}

          {state.kind === "error" && (
            <Message
              title={t("Messages could not be loaded.")}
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
                  {t("Try again")}
                </button>
              }
            />
          )}

          {state.kind === "ready" && (
            <MessageThread
              messages={state.messages.map((message) => ({
                ...message,
                mine: !message.from_admin,
                author: message.from_admin ? (message.author ?? t("YZU Judge team")) : t("You"),
              }))}
              emptyText={t("No messages yet. When the YZU Judge team writes to you, it shows up here and you can reply.")}
              placeholder={t("Write a message…")}
              // Only the team starts a conversation; the box to reply appears with their first message.
              onSend={state.messages.some((message) => message.from_admin) ? send : undefined}
            />
          )}
        </div>
      </div>
    </AppShell>
  );
}
