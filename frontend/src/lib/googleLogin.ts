// "Continue with Google", the plain redirect way: the browser goes to Google and comes
// back to /auth/google with a one-time code, which our server trades for the identity.
// No Google script runs on our pages, so the Content-Security-Policy stays strict.

// Set at build time. Without it the button is hidden.
const CLIENT_ID: string = import.meta.env.VITE_GOOGLE_CLIENT_ID ?? "";

export const googleLoginEnabled = CLIENT_ID !== "";

const PENDING_KEY = "yzu-judge:google-login";

export interface PendingGoogleLogin {
  state: string;
  verifier: string;
  // Where to go after signing in.
  from: string;
}

export function googleRedirectUri(): string {
  return `${window.location.origin}/auth/google`;
}

function base64Url(bytes: Uint8Array): string {
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function randomText(): string {
  return base64Url(crypto.getRandomValues(new Uint8Array(32)));
}

export async function startGoogleLogin(from: string): Promise<void> {
  const state = randomText();
  const verifier = randomText();
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));

  const pending: PendingGoogleLogin = { state, verifier, from };
  sessionStorage.setItem(PENDING_KEY, JSON.stringify(pending));

  const params = new URLSearchParams({
    client_id: CLIENT_ID,
    redirect_uri: googleRedirectUri(),
    response_type: "code",
    // Only the email: we have no use for the name or the photo.
    scope: "openid email",
    state,
    code_challenge: base64Url(new Uint8Array(digest)),
    code_challenge_method: "S256",
    // Always ask which account, because lab computers are shared.
    prompt: "select_account",
  });
  window.location.assign(`https://accounts.google.com/o/oauth2/v2/auth?${params}`);
}

// Returns what startGoogleLogin saved, once, and only if Google sent back the same
// state. Otherwise a stranger's link could sign someone in to the stranger's account.
export function takePendingGoogleLogin(state: string | null): PendingGoogleLogin | null {
  try {
    const stored = sessionStorage.getItem(PENDING_KEY);
    sessionStorage.removeItem(PENDING_KEY);
    if (!stored || !state) return null;
    const pending = JSON.parse(stored) as PendingGoogleLogin;
    return pending.state === state ? pending : null;
  } catch {
    return null;
  }
}
