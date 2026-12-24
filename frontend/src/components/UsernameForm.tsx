import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { useI18n } from "../i18n";
import { usernameError } from "../lib/username";
import Field from "./Field";
import { buttonGhostSmall, buttonPrimarySmall } from "./ui";

// Replaces the name on the account page while it is being changed.
export default function UsernameForm({ current, onClose }: { current: string; onClose: () => void }) {
  const { changeUsername } = useAuth();
  const { t } = useI18n();
  const [username, setUsername] = useState(current);
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const problem = usernameError(username);
    if (problem) {
      setError(t(problem));
      return;
    }
    if (username.trim() === current) {
      onClose();
      return;
    }

    setError("");
    setIsSaving(true);
    try {
      await changeUsername(username.trim());
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("Something went wrong. Please try again."));
      setIsSaving(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      onKeyDown={(event) => event.key === "Escape" && !isSaving && onClose()}
      noValidate
      className="w-full max-w-xs"
    >
      <Field
        id="username"
        label={t("Username")}
        autoComplete="username"
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
        autoFocus
        value={username}
        onChange={(event) => setUsername(event.target.value)}
        error={error}
        hint={t("You can also sign in with it.")}
      />
      <div className="mt-3 flex gap-2">
        <button type="submit" disabled={isSaving} className={buttonPrimarySmall}>
          {isSaving ? t("Saving…") : t("Save")}
        </button>
        <button type="button" disabled={isSaving} onClick={onClose} className={buttonGhostSmall}>
          {t("Cancel")}
        </button>
      </div>
    </form>
  );
}
