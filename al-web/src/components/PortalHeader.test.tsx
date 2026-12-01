import { cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { afterEach, describe, expect, it } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import type { AuthService, AuthUser, PortalRole } from '../services/authService';
import { PortalHeader } from './PortalHeader';

function signedIn(role: PortalRole, profile: Pick<AuthUser, 'email' | 'displayName'>): AuthService {
  const user: AuthUser = {
    uid: `${role}-1`,
    ...profile,
    getIdToken: async () => 'id-token',
    getIdTokenResult: async () => ({ claims: { role } }) as never,
  };
  return {
    subscribe(listener) {
      listener(user);
      return () => {};
    },
    signIn: async () => {},
    signOut: async () => {},
    resolveTrustedRole: async () => ({ role, denialReason: null }),
    getCurrentIdToken: async () => 'id-token',
  };
}

function renderHeader(service: AuthService) {
  render(
    <AuthProvider service={service} resetSession={() => {}}>
      <MemoryRouter>
        <PortalHeader />
      </MemoryRouter>
    </AuthProvider>,
  );
}

afterEach(cleanup);

describe('PortalHeader profile', () => {
  it.each([
    ['broker', 'Bob Murphy', 'Broker', 'BM'],
    ['underwriter', 'Uma Nolan', 'Underwriter', 'UN'],
  ] as const)('shows the signed-in %s by name, role and initials', async (role, displayName, roleName, initials) => {
    renderHeader(signedIn(role, { email: `${role}@test.com`, displayName }));

    expect(await screen.findByText(displayName)).toBeInTheDocument();
    expect(screen.getByText(roleName)).toBeInTheDocument();
    expect(screen.getByText(initials)).toBeInTheDocument();
    expect(screen.queryByText(`${role}@test.com`)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument();
  });

  it('falls back to the email when the account has no display name', async () => {
    renderHeader(signedIn('admin', { email: 'ops@test.com', displayName: null }));

    expect(await screen.findByText('ops@test.com')).toBeInTheDocument();
    expect(screen.getByText('Admin')).toBeInTheDocument();
    expect(screen.getByText('O')).toBeInTheDocument();
  });
});
