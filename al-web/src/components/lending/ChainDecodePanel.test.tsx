import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuditPackServiceContext } from '../../context/AuditPackContext';
import { ApiError } from '../../services/apiClient';
import type { AuditPackCall, AuditPackService, ChainDecode } from '../../services/auditPackService';
import { ChainDecodePanel } from './ChainDecodePanel';

const HASH = 'a'.repeat(64);
const AUDIT_TX = `0x${'e'.repeat(64)}`;
const MINT_TX = `0x${'b'.repeat(64)}`;

const call = (agent: string): AuditPackCall => ({
  id: `call-${agent}`, agent, provider: 'groq', model: 'm', output: 'x', created_at: null, sha256: 'c'.repeat(64), matches: true,
});

const decode: ChainDecode = {
  application_id: 'app-funded',
  network: 'amoy',
  chain_id: 80002,
  audit_registry: { hash: `0x${HASH}`, stored_at: 1793368451, transaction: { tx_hash: AUDIT_TX } },
  loan_note: {
    note: { token_id: 7, principal_cents: 27_000_000, apr_bps: 425, term_months: 360, loan_type_name: 'mortgage', minted_at: 1793368452 },
    transaction: { tx_hash: MINT_TX },
  },
  record: {
    applicationId: 'app-funded', creditMemo: 'Approve.', decision: 'approved', loanType: 'mortgage', principalCents: 27_000_000,
    riskTier: 'A', signedOffAt: '2026-11-28T10:00:00.000Z', termMonths: 360, underwriterId: 'underwriter1', aiCalls: [],
  },
  agent_calls: ['affordability', 'valuation', 'market', 'strategist'].map(call),
  verification: {
    computed_hash: HASH, stored_hash: HASH, loan_note_hash: HASH, on_chain_hash: HASH, on_chain_checked: true, calls_match: true, verified: true,
  },
};

afterEach(cleanup);

const unnamed: AuditPackService['userName'] = () => Promise.resolve(null);

type Viewer = 'broker' | 'underwriter';

function renderPanel(chainDecode: AuditPackService['chainDecode'], userName = unnamed, viewer: Viewer = 'underwriter') {
  render(
    <AuditPackServiceContext.Provider value={{ getAuditPack: vi.fn(), chainDecode, userName }}>
      <ChainDecodePanel applicationId="app-funded" viewer={viewer} />
    </AuditPackServiceContext.Provider>,
  );
}

async function openPanel(chainDecode: AuditPackService['chainDecode'], userName = unnamed, viewer: Viewer = 'underwriter') {
  renderPanel(chainDecode, userName, viewer);
  await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check on the blockchain' })));
}

function row(section: HTMLElement, label: string) {
  return within(section).getByText(label).closest('div') as HTMLElement;
}

describe('chain decode panel', () => {
  it('asks al-core nothing until it is opened', async () => {
    const chainDecode = vi.fn().mockResolvedValue(decode);
    renderPanel(chainDecode);
    await act(async () => {});
    expect(chainDecode).not.toHaveBeenCalled();

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check on the blockchain' })));
    expect(chainDecode).toHaveBeenCalledExactlyOnceWith('app-funded');
  });

  it('says verified when the record and the note match the chain', async () => {
    await openPanel(vi.fn().mockResolvedValue(decode));
    expect(screen.getByText('Verified: the blockchain matches this loan file')).toBeInTheDocument();
    expect(screen.queryByText(/Mismatch/)).not.toBeInTheDocument();
  });

  it('says mismatch, and why, when the record no longer has the fingerprint on the chain', async () => {
    const tampered = { ...decode, verification: { ...decode.verification, computed_hash: 'f'.repeat(64), verified: false } };
    await openPanel(vi.fn().mockResolvedValue(tampered));
    expect(screen.getByText('Mismatch: the loan file no longer matches what was recorded on the blockchain')).toBeInTheDocument();
    expect(screen.getByText(/The decision record has changed since the loan note was minted/)).toBeInTheDocument();
  });

  it.each([
    ['nothing is recorded on the blockchain', { audit_registry: { ...decode.audit_registry, hash: null } },
      'Nothing was recorded on the blockchain for this decision.'],
    ['an AI agent report has changed', { verification: { ...decode.verification, calls_match: false } },
      'An AI agent report has changed since the loan note was minted.'],
    ['the blockchain holds no loan note', { loan_note: { ...decode.loan_note, note: null } },
      'The blockchain holds no loan note for this loan file.'],
    ['only al-core says the record is not verified', { verification: { ...decode.verification, verified: false } },
      'The fingerprint stored with the record does not match the record.'],
  ])('says mismatch when %s', async (_case, change, reason) => {
    await openPanel(vi.fn().mockResolvedValue({ ...decode, ...change }));
    const verdict = screen.getByText(/^Mismatch/).parentElement as HTMLElement;
    expect(verdict).toHaveTextContent(reason);
    expect(screen.queryByText(/^Verified/)).not.toBeInTheDocument();
  });

  it('says the fingerprint was stored when the loan note was minted, not at sign-off', async () => {
    await openPanel(vi.fn().mockResolvedValue(decode));
    expect(screen.getByText(/the fingerprint stored on the blockchain when the loan note was minted/)).toBeInTheDocument();
    expect(screen.getByText(/stored on the blockchain when the loan note was minted; any later change/)).toBeInTheDocument();
    expect(screen.getByText(/^Fingerprint stored at mint,/)).toBeInTheDocument();
    expect(screen.queryByText(/since sign-off|at sign-off/)).not.toBeInTheDocument();
  });

  it('never ticks a loan term the record does not hold, and says partly verified', async () => {
    const { principalCents: _amount, termMonths: _term, loanType: _type, ...bare } = decode.record;
    await openPanel(vi.fn().mockResolvedValue({ ...decode, record: bare }));
    const note = screen.getByRole('region', { name: 'Loan note' });

    for (const label of ['Amount', 'Term', 'Loan type']) {
      expect(row(note, label)).toHaveTextContent('Not in the record');
      expect(row(note, label)).not.toHaveTextContent(/Matches|Differs/);
    }
    expect(screen.getByText(/^Partly verified/)).toBeInTheDocument();
    expect(screen.queryByText(/^Verified/)).not.toBeInTheDocument();
    expect(screen.queryByText(/holds the approved terms/)).not.toBeInTheDocument();
  });

  it('says mismatch, not partly verified, when one term is missing and another differs', async () => {
    const { principalCents: _amount, ...partial } = decode.record;
    await openPanel(vi.fn().mockResolvedValue({ ...decode, record: { ...partial, termMonths: 240 } }));
    expect(screen.getByText(/^Mismatch/)).toBeInTheDocument();
    expect(screen.queryByText(/^Partly verified/)).not.toBeInTheDocument();
  });

  it('lists the loan note in plain terms, checked against the approved loan', async () => {
    await openPanel(vi.fn().mockResolvedValue(decode));
    const note = screen.getByRole('region', { name: 'Loan note' });

    // h3: the panel sits in the Audit pack card, whose title is an h2.
    expect(within(note).getByRole('heading', { level: 3, name: 'Loan note #7' })).toBeInTheDocument();
    expect(row(note, 'Amount')).toHaveTextContent('€270,000');
    expect(row(note, 'Amount')).toHaveTextContent('Matches the approved loan');
    expect(row(note, 'Rate')).toHaveTextContent('4.25%');
    expect(row(note, 'Rate')).not.toHaveTextContent('Matches');
    expect(row(note, 'Term')).toHaveTextContent('30 years');
    expect(row(note, 'Loan type')).toHaveTextContent('Mortgage');
    expect(within(note).getByRole('link', { name: 'View on Polygonscan' })).toHaveAttribute('href', expect.stringContaining(MINT_TX));
  });

  it('flags a note term that differs from the approved loan', async () => {
    await openPanel(vi.fn().mockResolvedValue({ ...decode, record: { ...decode.record, termMonths: 240 } }));
    expect(row(screen.getByRole('region', { name: 'Loan note' }), 'Term')).toHaveTextContent('Differs from the approved loan');
    expect(screen.getByText(/^Mismatch/)).toBeInTheDocument();
  });

  it('shows the decision record with the agents whose reports it includes', async () => {
    await openPanel(vi.fn().mockResolvedValue(decode));
    const record = screen.getByRole('region', { name: 'Decision record' });

    expect(within(record).getByRole('heading', { level: 3, name: 'Decision record' })).toBeInTheDocument();
    expect(row(record, 'Decision')).toHaveTextContent('Approved');
    expect(row(record, 'Risk tier')).toHaveTextContent('A');
    expect(row(record, 'Signed off by')).toHaveTextContent('28 Nov 2026');
    expect(row(record, '4 AI agent reports included')).toHaveTextContent('Affordability, Valuation, Market, Strategist');
    expect(within(record).getByText(/any later change to the record breaks the match/)).toBeInTheDocument();
    expect(within(record).getByRole('link', { name: 'View on Polygonscan' })).toHaveAttribute('href', expect.stringContaining(AUDIT_TX));
  });

  it('names the underwriter who signed off when their profile can be read', async () => {
    const userName = vi.fn<AuditPackService['userName']>().mockResolvedValue('Uma Nolan');
    await openPanel(vi.fn().mockResolvedValue(decode), userName);
    const signedOff = row(screen.getByRole('region', { name: 'Decision record' }), 'Signed off by');

    expect(userName).toHaveBeenCalledExactlyOnceWith('underwriter1');
    expect(signedOff).toHaveTextContent('Uma Nolan');
    expect(signedOff).not.toHaveTextContent('underwriter1');
  });

  it('says an underwriter, not their id, when their profile cannot be read', async () => {
    await openPanel(vi.fn().mockResolvedValue(decode), vi.fn().mockRejectedValue(new Error('permission-denied')));
    const signedOff = row(screen.getByRole('region', { name: 'Decision record' }), 'Signed off by');
    expect(signedOff).toHaveTextContent('An underwriter');
    expect(signedOff).not.toHaveTextContent('underwriter1');
  });

  it('does not read the underwriter profile for a broker, who may not read it', async () => {
    const userName = vi.fn<AuditPackService['userName']>().mockResolvedValue('Uma Nolan');
    await openPanel(vi.fn().mockResolvedValue(decode), userName, 'broker');
    const signedOff = row(screen.getByRole('region', { name: 'Decision record' }), 'Signed off by');
    expect(userName).not.toHaveBeenCalled();
    expect(signedOff).toHaveTextContent('An underwriter');
    expect(signedOff).not.toHaveTextContent('underwriter1');
  });

  it('keeps the hashes behind a closed technical details toggle', async () => {
    await openPanel(vi.fn().mockResolvedValue(decode));
    const details = screen.getByText('Technical details').closest('details') as HTMLElement;

    expect(details).not.toHaveAttribute('open');
    expect(within(details).getByText(MINT_TX)).toBeInTheDocument();
    expect(within(details).getByText(AUDIT_TX)).toBeInTheDocument();
    expect(within(details).getAllByText(`0x${HASH}`)).toHaveLength(2);
    expect(within(details).getByText('amoy (chain 80002)')).toBeInTheDocument();
  });

  it('shows no explorer link off amoy', async () => {
    await openPanel(vi.fn().mockResolvedValue({ ...decode, network: 'localhost' }));
    expect(screen.queryByRole('link', { name: 'View on Polygonscan' })).not.toBeInTheDocument();
  });

  it('says the check is not available when al-core answers 404', async () => {
    await openPanel(vi.fn().mockRejectedValue(new ApiError('http', 'Not Found', 404)));
    expect(screen.getByText("The blockchain check isn't available for this loan file.")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Check on the blockchain' })).toBeInTheDocument();
  });

  it('shows why the chain could not be read and can try again', async () => {
    const chainDecode = vi.fn()
      .mockRejectedValueOnce(new ApiError('http', 'the chain could not be read: ConnectionError', 502))
      .mockResolvedValueOnce(decode);
    await openPanel(chainDecode);

    expect(screen.getByRole('alert')).toHaveTextContent('The chain could not be read: ConnectionError.');
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Try again' })));
    expect(chainDecode).toHaveBeenCalledTimes(2);
    expect(screen.getByText('Verified: the blockchain matches this loan file')).toBeInTheDocument();
  });
});
