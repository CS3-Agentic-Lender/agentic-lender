import { useEffect, useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { Mark } from '../components/Mark';
import { AuthLoadingPage } from '../components/auth/AuthLoadingPage';
import { SessionRetryPage } from '../components/auth/SessionRetryPage';
import { signInDestination } from '../utils/portalHomeFor';
import { useAuth } from '../context/AuthContext';
import { getSignInErrorMessage } from '../services/authService';

export function LoginPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const { state } = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (auth.status !== 'authenticated') {
      return;
    }

    navigate(signInDestination(auth.role, state), { replace: true });
  }, [auth.status, auth.role, navigate, state]);

  if (auth.status === 'loading') {
    return <AuthLoadingPage />;
  }

  if (auth.status === 'authenticated') {
    return <AuthLoadingPage />;
  }

  if (auth.status === 'error') {
    return <SessionRetryPage />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);

    try {
      await auth.signIn(email, password);
    } catch (signInError) {
      setError(getSignInErrorMessage(signInError));
    }
  };

  return (
    <main className="grid min-h-screen place-items-center bg-oat px-6 py-16 text-ink">
      <section className="w-full max-w-xl rounded-2xl border border-line bg-surface p-8 shadow-sm sm:p-12">
        <div className="text-pine">
          <Mark />
        </div>

        <p className="mt-12 font-mono text-xs font-medium uppercase tracking-widest text-muted">
          Staff portal
        </p>
        <h1 className="mt-4 text-4xl font-semibold tracking-tight sm:text-5xl">
          Portal access
        </h1>
        <p className="mt-5 max-w-prose text-base leading-7 text-muted">
          Sign in with your broker, underwriter or admin account.
        </p>

        <form className="mt-10 grid gap-5" onSubmit={(event) => void handleSubmit(event)}>
          <div>
            <label className="mb-2 block font-semibold" htmlFor="email">
              Email address
            </label>
            <input
              autoComplete="email"
              className="min-h-12 w-full rounded-lg border border-line bg-surface px-4 text-ink disabled:opacity-60"
              disabled={auth.action === 'signing-in'}
              id="email"
              onChange={(event) => setEmail(event.target.value)}
              required
              type="email"
              value={email}
            />
          </div>
          <div>
            <label className="mb-2 block font-semibold" htmlFor="password">
              Password
            </label>
            <div className="relative">
              <input
                autoComplete="current-password"
                className="min-h-12 w-full rounded-lg border border-line bg-surface pr-14 pl-4 text-ink disabled:opacity-60"
                disabled={auth.action === 'signing-in'}
                id="password"
                onChange={(event) => setPassword(event.target.value)}
                required
                type={showPassword ? 'text' : 'password'}
                value={password}
              />
              <button
                aria-label={`${showPassword ? 'Hide' : 'Show'} password`}
                aria-pressed={showPassword}
                className="absolute top-1/2 right-0.5 grid h-11 w-11 -translate-y-1/2 cursor-pointer place-items-center rounded-lg text-muted transition-colors duration-200 hover:text-pine focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-pine"
                onClick={() => setShowPassword((shown) => !shown)}
                type="button"
              >
                <svg aria-hidden="true" className="h-5 w-5" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" viewBox="0 0 24 24">
                  <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
                  <circle cx="12" cy="12" r="3" />
                  {showPassword ? <path d="m3 3 18 18" /> : null}
                </svg>
              </button>
            </div>
          </div>

          {error ? (
            <p aria-live="polite" className="rounded-lg border border-error/30 bg-error/5 p-3 text-sm text-error">
              {error}
            </p>
          ) : null}

          <button
            className="min-h-12 cursor-pointer rounded-lg bg-pine px-5 py-3 font-semibold text-surface transition-colors hover:bg-pine-pressed disabled:cursor-not-allowed disabled:opacity-60"
            disabled={auth.action === 'signing-in'}
            type="submit"
          >
            {auth.action === 'signing-in' ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  );
}
