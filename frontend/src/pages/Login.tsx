import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiError, unverifiedEmail } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import AuthLayout from "../components/AuthLayout";
import Field from "../components/Field";
import GoogleSignIn from "../components/GoogleSignIn";
import { buttonPrimary, focusRing } from "../components/ui";
import { useI18n } from "../i18n";

interface Errors {
  username?: string;
  password?: string;
}

export default function Login() {
  const { login, sessionExpired } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const from = location.state?.from?.pathname ?? "/problems";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    const nextErrors: Errors = {};
    if (!username.trim()) nextErrors.username = t("Enter your username or email.");
    if (!password) nextErrors.password = t("Enter your password.");
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    setIsSubmitting(true);

    try {
      await login(username.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      const unverified = unverifiedEmail(err);
      if (unverified) {
        navigate("/verify-email", { state: { email: unverified.email, from } });
      } else if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(t("Something went wrong. Please try again."));
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthLayout title={t("Welcome back")} subtitle={t("Sign in to keep practicing for the CPE.")}>
      {sessionExpired && (
        <p role="status" className="mb-6 rounded-lg border border-yzu-yellow/40 bg-yzu-yellow/10 px-3 py-2 text-sm text-yzu-yellow">
          {t("Your session expired. Sign in again to continue where you left off.")}
        </p>
      )}

      <GoogleSignIn from={from} />

      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-6">
        <Field
          id="username"
          label={t("Username or email")}
          autoComplete="username"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          error={errors.username}
        />
        <Field
          id="password"
          label={t("Password")}
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          error={errors.password}
        />

        <Link
          to="/forgot-password"
          className={`-mt-3 self-end rounded-sm text-sm text-neutral-400 underline-offset-4 hover:text-white hover:underline ${focusRing}`}
        >
          {t("Forgot password?")}
        </Link>

        {error && (
          <p role="alert" className="rounded-lg border border-yzu-red/40 bg-yzu-red/10 px-3 py-2 text-sm text-red-300">
            {error}
          </p>
        )}

        <button type="submit" disabled={isSubmitting} className={buttonPrimary}>
          {isSubmitting ? t("Signing in…") : t("Sign in")}
        </button>
      </form>

      <p className="mt-8 text-center text-sm text-neutral-400">
        {t("New to YZU Judge?")}{" "}
        <Link to="/register" className={`rounded-sm font-semibold text-white underline-offset-4 hover:underline ${focusRing}`}>
          {t("Create a free account")}
        </Link>
      </p>
    </AuthLayout>
  );
}
