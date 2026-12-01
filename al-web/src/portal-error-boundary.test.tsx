import { cleanup, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { preloadPages } from './routes';
import { FakeBusinessService, renderAdmin } from './test/adminHarness';

// The page chunks load before any test renders a route, so a busy machine's slow first import is not timed.
await preloadPages();

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

// A business service whose applications list throws, as a page bug or a broken chunk would.
class ThrowingBusinessService extends FakeBusinessService {
  subscribeToApplications = (): () => void => {
    throw new Error('page bug');
  };
}

describe('portal error screen', () => {
  it('shows a reload screen with a working header instead of a blank page when a page throws', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const { user } = renderAdmin('/admin/business', { business: new ThrowingBusinessService() });

    expect(await screen.findByRole('heading', { level: 1, name: 'Something went wrong' })).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('Reload to try again.');

    const reload = vi.fn();
    vi.stubGlobal('location', { ...window.location, reload });
    await user.click(screen.getByRole('button', { name: 'Reload' }));
    expect(reload).toHaveBeenCalledOnce();
    vi.unstubAllGlobals();

    await user.click(screen.getByRole('link', { name: 'Staff' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Staff' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Something went wrong' })).not.toBeInTheDocument();
  });
});
