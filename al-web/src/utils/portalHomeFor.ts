import type { PortalRole, TrustedRole } from '../services/authService';

const PORTAL_HOMES: Record<PortalRole, string> = {
  broker: '/broker',
  underwriter: '/underwriter',
  admin: '/admin',
};

export function isPortalRole(role: TrustedRole | null): role is PortalRole {
  return role !== null && role in PORTAL_HOMES;
}

export function portalHomeFor(role: TrustedRole | null) {
  return isPortalRole(role) ? PORTAL_HOMES[role] : '/forbidden';
}

// Where sign-in lands: the page a signed-out user was sent away from, when it lies inside the signed-in role's
// own portal; otherwise the role's home. The router state only ever holds an in-app path, and checking the
// portal prefix keeps a stale or tampered value from sending anyone to a page their role cannot open.
export function signInDestination(role: TrustedRole | null, state: unknown) {
  const home = portalHomeFor(role);
  const from = (state as { from?: { pathname?: unknown; search?: unknown; hash?: unknown } } | null)?.from;
  if (!isPortalRole(role) || typeof from?.pathname !== 'string') return home;
  if (from.pathname !== home && !from.pathname.startsWith(`${home}/`)) return home;
  const search = typeof from.search === 'string' ? from.search : '';
  const hash = typeof from.hash === 'string' ? from.hash : '';
  return `${from.pathname}${search}${hash}`;
}
