import { PaperPlaneRight } from "@phosphor-icons/react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { ApiError } from "../api/client";
import { useI18n } from "../i18n";
import { formatDateTime, formatRelative } from "../lib/format";
import { buttonPrimarySmall, focusRing } from "./ui";

export const MAX_MESSAGE_LENGTH = 2000;

export interface ThreadMessage {
  id: number;
  mine: boolean;
  author: string;
  body: string;
  created_at: string;
  read_at?: string | null;
}

interface MessageThreadProps {
  messages: ThreadMessage[];
  emptyText: string;
  placeholder: string;
  // Leave out to show the thread without the box to answer.
  onSend?: (body: string) => Promise<void>;
}

// A conversation, oldest at the top, with the box to answer under it.
// Used by students for their thread with the team and by admins for any student's.
export default function MessageThread({ messages, emptyText, placeholder, onSend }: MessageThreadProps) {
  const { t } = useI18n();
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const lastId = messages.at(-1)?.id;

  // Keep the newest message in view when the thread opens and when one arrives.
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "nearest" });
  }, [lastId]);

  const lastMine = [...messages].reverse().find((message) => message.mine);

  async function send(event?: FormEvent) {
    event?.preventDefault();
    const body = draft.trim();
    if (!body || sending || !onSend) return;

    setSending(true);
    setError("");
    try {
      await onSend(body);
      setDraft("");
    } catch (sendError) {
      setError(sendError instanceof ApiError ? sendError.message : t("The message could not be sent."));
    } finally {
      setSending(false);
    }
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      void send();
    }
  }

  return (
    <div className="flex flex-col gap-6">
      {messages.length === 0 ? (
        <p className="border-y border-white/10 px-4 py-12 text-center text-base text-neutral-400">{emptyText}</p>
      ) : (
        <ol className="flex flex-col gap-4" aria-label={t("Messages")}>
          {messages.map((message) => (
            <li key={message.id} className={`flex flex-col gap-1 ${message.mine ? "items-end" : "items-start"}`}>
              <span className="px-1 font-mono text-xs text-neutral-500">
                {message.author} ·{" "}
                <time dateTime={message.created_at} title={formatDateTime(message.created_at)}>
                  {formatRelative(message.created_at)}
                </time>
              </span>
              <p
                className={`max-w-[min(36rem,90%)] rounded-2xl px-4 py-3 text-base leading-relaxed break-words whitespace-pre-wrap ${
                  message.mine
                    ? "rounded-br-md bg-white text-black"
                    : "rounded-bl-md border border-white/10 bg-ink-2 text-neutral-100"
                }`}
              >
                {message.body}
              </p>
              {message === lastMine && message.read_at && (
                <span className="px-1 font-mono text-xs text-neutral-500">{t("Seen")}</span>
              )}
            </li>
          ))}
        </ol>
      )}
      <div ref={endRef} />

      {onSend && (
        <form onSubmit={(event) => void send(event)} className="flex flex-col gap-3">
          <label className="sr-only" htmlFor="message-body">
            {placeholder}
          </label>
          <textarea
            id="message-body"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={onKeyDown}
            placeholder={placeholder}
            maxLength={MAX_MESSAGE_LENGTH}
            rows={4}
            className={`w-full resize-y rounded-xl border border-white/10 bg-ink-1 px-4 py-3 text-base text-white placeholder:text-neutral-500 ${focusRing}`}
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="font-mono text-xs text-neutral-500">
              {draft.length > MAX_MESSAGE_LENGTH - 200 ? `${draft.length} / ${MAX_MESSAGE_LENGTH}` : t("Ctrl + Enter to send")}
            </span>
            <button type="submit" disabled={!draft.trim() || sending} className={buttonPrimarySmall}>
              <PaperPlaneRight size={16} aria-hidden="true" />
              {sending ? t("Sending…") : t("Send")}
            </button>
          </div>
          {error && (
            <p role="alert" className="text-sm text-red-300">
              {error}
            </p>
          )}
        </form>
      )}
    </div>
  );
}
