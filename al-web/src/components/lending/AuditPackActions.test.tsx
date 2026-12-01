import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuditPackServiceContext } from '../../context/AuditPackContext';
import { ApiError } from '../../services/apiClient';
import type { AuditPack, AuditPackService } from '../../services/auditPackService';
import { AuditPackActions, verificationSummary } from './AuditPackActions';

const verification = {
  computed_hash: 'h', stored_hash: 'h', loan_note_hash: 'h', on_chain_hash: 'h',
  on_chain_checked: true, calls_match: true, verified: true,
};

const pack: AuditPack = {
  application_id: 'app-funded',
  audit_hash: 'h',
  record: { applicationId: 'app-funded', riskTier: 'A' },
  application: { id: 'app-funded', status: 'Funded' },
  valuation: null,
  affordability: null,
  policy_gate: null,
  agent_calls: [],
  audit_tx_hash: '0xaudit',
  verification,
};

// The blockchain check is never opened in these tests, so al-core is never asked for it.
const notDeployed: AuditPackService['chainDecode'] = () => Promise.reject(new ApiError('http', 'Not Found', 404));

let created: Blob[] = [];
let names: string[] = [];

beforeEach(() => {
  created = [];
  names = [];
  URL.createObjectURL = vi.fn((blob: Blob) => {
    created.push(blob);
    return `blob:${created.length}`;
  });
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    names.push(this.download);
  });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function renderActions(getAuditPack: AuditPackService['getAuditPack']) {
  return render(
    <AuditPackServiceContext.Provider value={{ getAuditPack, chainDecode: notDeployed, userName: () => Promise.resolve(null) }}>
      <AuditPackActions applicationId="app-funded" viewer="underwriter" />
    </AuditPackServiceContext.Provider>,
  );
}

describe('audit pack actions', () => {
  it('fetches the pack once for both downloads and names the files after the application', async () => {
    const getAuditPack = vi.fn<AuditPackService['getAuditPack']>().mockResolvedValue(pack);
    renderActions(getAuditPack);

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Download CSV' })));
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Download PDF' })));

    expect(getAuditPack).toHaveBeenCalledExactlyOnceWith('app-funded');
    expect(names).toEqual(['audit-pack-app-funded.csv', 'audit-pack-app-funded.pdf']);
    expect(created.map((blob) => blob.type)).toEqual(['text/csv;charset=utf-8', 'application/pdf']);
    await vi.waitFor(() => expect(URL.revokeObjectURL).toHaveBeenCalledTimes(2));
    expect(await created[0].text()).toContain('record,riskTier,A');
    expect(await created[1].text()).toMatch(/^%PDF-1\.4/);
  });

  it('revokes the file URL only after the click has been handed to the browser', async () => {
    const getAuditPack = vi.fn<AuditPackService['getAuditPack']>().mockResolvedValue(pack);
    renderActions(getAuditPack);
    // Some browsers (older Safari) start the download after click() returns and cancel it if the URL is already gone.
    const order: string[] = [];
    vi.mocked(HTMLAnchorElement.prototype.click).mockImplementation(function (this: HTMLAnchorElement) {
      order.push(`click ${this.href}`);
    });
    vi.mocked(URL.revokeObjectURL).mockImplementation((url: string) => {
      order.push(`revoke ${url}`);
    });

    vi.useFakeTimers();
    try {
      await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Download CSV' })));
      expect(order).toEqual(['click blob:1']);
      expect(URL.revokeObjectURL).not.toHaveBeenCalled();

      await act(async () => vi.runAllTimers());
      expect(order).toEqual(['click blob:1', 'revoke blob:1']);
      expect(URL.revokeObjectURL).toHaveBeenCalledExactlyOnceWith('blob:1');
    } finally {
      vi.useRealTimers();
    }
  });

  it('disables both buttons and says it is preparing while the pack loads', async () => {
    let resolve!: (value: AuditPack) => void;
    const getAuditPack = vi.fn<AuditPackService['getAuditPack']>(() => new Promise((done) => { resolve = done; }));
    renderActions(getAuditPack);

    fireEvent.click(screen.getByRole('button', { name: 'Download PDF' }));
    expect(screen.getByRole('status')).toHaveTextContent('Preparing the audit pack…');
    expect(screen.getByRole('button', { name: 'Download PDF' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Download CSV' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Download CSV' }));
    await act(async () => resolve(pack));

    expect(getAuditPack).toHaveBeenCalledOnce();
    expect(names).toEqual(['audit-pack-app-funded.pdf']);
  });

  it('shows the backend verification once fetched', async () => {
    renderActions(vi.fn<AuditPackService['getAuditPack']>().mockResolvedValue(pack));
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Download CSV' })));

    expect(screen.getByText('Verified: the record, the loan note and the registry agree.')).toBeInTheDocument();
  });

  it.each([
    [new ApiError('http', 'not yet', 409), 'The audit pack is available once the loan note is minted.'],
    [new ApiError('http', 'Forbidden', 403), 'You are not allowed to download this audit pack.'],
    [new ApiError('network', 'offline'), 'Could not reach the server. Check your connection and try again.'],
  ])('shows an error and downloads nothing for %s', async (error, message) => {
    renderActions(vi.fn<AuditPackService['getAuditPack']>().mockRejectedValue(error));
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Download PDF' })));

    expect(screen.getByRole('alert')).toHaveTextContent(message);
    expect(names).toEqual([]);
    expect(screen.getByRole('button', { name: 'Download PDF' })).toBeEnabled();
  });
});

describe('verification summary', () => {
  it('says the registry was not checked without calling that a failure', () => {
    expect(verificationSummary({ ...verification, on_chain_hash: null, on_chain_checked: false })).toEqual({
      verified: true,
      headline: 'Verified: the record and the loan note agree.',
      problems: [],
      registryNote: 'The registry was not checked.',
    });
  });

  it('compares the loan note and registry with the computed hash, as al-core does', () => {
    expect(verificationSummary({
      computed_hash: 'c', stored_hash: 's', loan_note_hash: 'c', on_chain_hash: 'c',
      on_chain_checked: true, calls_match: true, verified: false,
    }).problems).toEqual(['the record does not match its stored hash']);
  });

  it('lists every check that failed', () => {
    expect(verificationSummary({
      computed_hash: 'x', stored_hash: 'h', loan_note_hash: 'y', on_chain_hash: null,
      on_chain_checked: true, calls_match: false, verified: false,
    })).toEqual({
      verified: false,
      headline: 'Not verified.',
      problems: [
        'the record does not match its stored hash',
        'the loan note holds a different hash',
        'the registry holds no hash',
        'an AI call does not match the record',
      ],
      registryNote: null,
    });
  });
});
