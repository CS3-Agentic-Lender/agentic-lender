import { describe, expect, it } from 'vitest';
import { signInDestination } from './portalHomeFor';

const from = (pathname: string, search = '', hash = '') => ({ from: { pathname, search, hash } });

describe('sign-in destination', () => {
  it('returns to a requested page inside the role\'s own portal, with its query and hash', () => {
    expect(signInDestination('underwriter', from('/underwriter/applications/LN-1', '?tab=memo', '#dti'))).toBe(
      '/underwriter/applications/LN-1?tab=memo#dti',
    );
    expect(signInDestination('broker', from('/broker'))).toBe('/broker');
  });

  it.each([
    ['another role\'s portal', 'broker', '/admin/staff', '/broker'],
    ['a path that only shares the prefix', 'broker', '/brokerage', '/broker'],
    ['a protocol-relative URL', 'admin', '//evil.example/admin', '/admin'],
    ['an absolute URL', 'admin', 'https://evil.example/admin', '/admin'],
    ['the login page', 'underwriter', '/login', '/underwriter'],
  ] as const)('goes to the role home instead of %s', (_, role, pathname, home) => {
    expect(signInDestination(role, from(pathname))).toBe(home);
  });

  it('goes to the role home with no requested page, and refuses a role with no portal', () => {
    expect(signInDestination('admin', null)).toBe('/admin');
    expect(signInDestination('admin', { from: { pathname: 42 } })).toBe('/admin');
    expect(signInDestination('borrower', from('/broker'))).toBe('/forbidden');
  });
});
