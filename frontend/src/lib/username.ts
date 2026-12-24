import type { Key } from "../i18n";

// The same rules the server checks, so the form can answer right away.
// Returns a translation key, or undefined when the username is fine.
export function usernameError(username: string): Key | undefined {
  const name = username.trim();
  if (!name) return "Choose a username.";
  if (name.length < 3) return "Use at least 3 characters.";
  if (name.length > 32) return "Use at most 32 characters.";
  if (/\s/.test(name)) return "Usernames cannot contain spaces.";
  return undefined;
}
