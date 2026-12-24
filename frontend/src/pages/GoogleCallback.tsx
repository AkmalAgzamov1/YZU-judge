import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError, authApi } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import AuthLayout from "../components/AuthLayout";
import { buttonPrimary } from "../components/ui";
import { useI18n } from "../i18n";
import { tr } from "../i18n/translate";
import { googleRedirectUri, takePendingGoogleLogin } from "../lib/googleLogin";

// Google sends people back here with ?code=…&state=…, or ?error=… when they cancel.
export default function GoogleCallback() {
  const { signInWithToken } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [error, setError] = useState("");
  // The code works once, and React runs effects twice in development.
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    async function finish() {
      const pending = takePendingGoogleLogin(params.get("state"));

      if (params.get("error") === "access_denied") {
        navigate("/login", { replace: true });
        return;
      }

      const code = params.get("code");
      if (!pending || !code) {
        setError(tr("Google sign in did not work. Please try again."));
        return;
      }

      try {
        const result = await authApi.google({
          code,
          code_verifier: pending.verifier,
          redirect_uri: googleRedirectUri(),
        });
        await signInWithToken(result.access_token);
        navigate(pending.from, { replace: true });
      } catch (err) {
        setError(err instanceof ApiError ? err.message : tr("Something went wrong. Please try again."));
      }
    }

    void finish();
  }, [navigate, params, signInWithToken]);

  return (
    <AuthLayout
      title={error ? t("Could not sign you in") : t("Signing in…")}
      subtitle={error ? "" : t("Checking your Google account.")}
    >
      {error && (
        <>
          <p role="alert" className="rounded-lg border border-yzu-red/40 bg-yzu-red/10 px-3 py-2 text-sm text-red-300">
            {error}
          </p>
          <Link to="/login" replace className={`${buttonPrimary} mt-6 w-full`}>
            {t("Sign in")}
          </Link>
        </>
      )}
    </AuthLayout>
  );
}
