import { Component, type ErrorInfo, type ReactNode } from 'react';
import { PortalHeader } from './PortalHeader';

interface ErrorBoundaryProps {
  // The current path: moving to another page clears the error, so the header's links still work.
  pathname: string;
  children: ReactNode;
}

interface ErrorBoundaryState {
  pathname: string;
  failed: boolean;
}

// Catches a page that throws while rendering, or whose code chunk fails to load, so the portal shows a way out
// instead of a blank screen.
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { pathname: this.props.pathname, failed: false };

  static getDerivedStateFromError(): Partial<ErrorBoundaryState> {
    return { failed: true };
  }

  static getDerivedStateFromProps(props: ErrorBoundaryProps, state: ErrorBoundaryState): Partial<ErrorBoundaryState> | null {
    return props.pathname === state.pathname ? null : { pathname: props.pathname, failed: false };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('A portal page failed to render', error, info.componentStack);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="min-h-screen bg-oat text-ink">
        <PortalHeader />
        <main className="mx-auto grid w-full max-w-6xl place-items-center px-6 py-16 text-center">
          <div role="alert">
            <h1 className="text-4xl font-semibold tracking-tight">Something went wrong</h1>
            <p className="mt-4 leading-7 text-muted">This page could not be shown. Reload to try again.</p>
          </div>
          <button
            className="mt-8 min-h-11 cursor-pointer rounded-lg bg-pine px-5 py-3 font-semibold text-surface transition-colors hover:bg-pine-pressed focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-pine"
            onClick={() => window.location.reload()}
            type="button"
          >
            Reload
          </button>
        </main>
      </div>
    );
  }
}
