import { useEffect, useId, useState, type ReactNode } from 'react';
import { useAuditPackService } from '../../context/AuditPackContext';
import { ApiError } from '../../services/apiClient';
import { chainDecodeFailureMessage, type ChainDecode } from '../../services/auditPackService';
import { formatDateTime, formatEuro, loanTypeLabel, plural } from '../../utils/formatters';
import { explorerTxUrl } from './LoanNotePanel';

type DecodeState =
  | { status: 'closed' } // never opened, so nothing has been asked
  | { status: 'loading' }
  | { status: 'unavailable' } // al-core answered 404: this loan file has no chain decode yet
  | { status: 'failed'; message: string }
  | { status: 'ready'; decode: ChainDecode };

// How one loan note term compares with the audit record. `missing`: the record holds no value to compare with, so it proves nothing.
type Check = 'matches' | 'differs' | 'missing';
type Verdict = { tone: 'verified' | 'partial' | 'mismatch'; text: string; reason: string };

// Hashes from the record are bare hex and the chain's are 0x-hex: compare them as one.
const bare = (hash: string) => hash.toLowerCase().replace(/^0x/, '');
const at = (seconds: number) => formatDateTime(new Date(seconds * 1000));
const capitalise = (text: string) => `${text.charAt(0).toUpperCase()}${text.slice(1)}`;
const text = (value: unknown) => (typeof value === 'string' && value !== '' ? value : 'Not recorded');

const iconPaths = {
  tick: <path d="M3.5 8.4 6.6 11.5 12.5 5" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" />,
  cross: <path d="m4.5 4.5 7 7m0-7-7 7" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />,
  alert: <path d="M8 3.5v5.5M8 12v.5" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />,
};

function Icon({ shape }: { shape: keyof typeof iconPaths }) {
  return (
    <svg aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" fill="none" viewBox="0 0 16 16">
      {iconPaths[shape]}
    </svg>
  );
}

const verdictStyle = {
  verified: { box: 'bg-success-soft text-success', icon: 'tick' },
  partial: { box: 'bg-neutral text-neutral-text', icon: 'alert' },
  mismatch: { box: 'bg-danger-soft text-error', icon: 'cross' },
} as const;

// The one-line answer and why, naming the first problem an underwriter would care about. The record and its fingerprint are
// built and stored on the blockchain by the mint (al-core app/mint.py, app/audit_store.py), not at sign-off.
function verdictOf(decode: ChainDecode, fieldChecks: Check[]): Verdict {
  const { verification, audit_registry: registry, loan_note: loanNote } = decode;
  const reason =
    registry.hash === null
      ? 'Nothing was recorded on the blockchain for this decision.'
      : bare(registry.hash) !== bare(verification.computed_hash)
        ? 'The decision record has changed since the loan note was minted, so its fingerprint no longer matches the one on the blockchain.'
        : !verification.calls_match
          ? 'An AI agent report has changed since the loan note was minted.'
          : loanNote.note === null
            ? 'The blockchain holds no loan note for this loan file.'
            : fieldChecks.includes('differs')
              ? 'The loan note on the blockchain differs from the approved loan.'
              : !verification.verified
                ? 'The fingerprint stored with the record does not match the record.'
                : null;
  if (reason !== null) {
    return { tone: 'mismatch', text: 'Mismatch: the loan file no longer matches what was recorded on the blockchain', reason };
  }
  if (fieldChecks.includes('missing')) {
    return {
      tone: 'partial',
      text: "Partly verified: the fingerprint matches, but the record doesn't hold every loan term to compare",
      reason: 'The decision record still has the fingerprint stored on the blockchain when the loan note was minted. A term marked "Not in the record" could not be checked against the loan note.',
    };
  }
  return {
    tone: 'verified',
    text: 'Verified: the blockchain matches this loan file',
    reason: 'The decision record still has the fingerprint stored on the blockchain when the loan note was minted, and the loan note holds the approved terms.',
  };
}

function Row({ label, value, check }: { label: string; value: ReactNode; check?: Check }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-2.5">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="ml-auto flex min-w-0 flex-wrap items-start justify-end gap-x-1.5 text-right break-words">
        {value}
        {check === 'matches' ? (
          <span className="inline-flex text-success" title="Matches the approved loan">
            <Icon shape="tick" />
            <span className="sr-only">Matches the approved loan</span>
          </span>
        ) : check === 'differs' ? (
          <span className="inline-flex items-start gap-1 text-sm font-medium text-error">
            <Icon shape="cross" />
            Differs from the approved loan
          </span>
        ) : check === 'missing' ? (
          <span className="text-sm text-muted">Not in the record</span>
        ) : null}
      </dd>
    </div>
  );
}

function ExplorerLink({ network, hash }: { network: string; hash: string | null }) {
  const href = explorerTxUrl(network, hash);
  return href ? (
    <a
      className="inline-flex min-h-11 items-center text-sm font-medium text-pine underline underline-offset-4 hover:opacity-80"
      href={href}
      rel="noreferrer"
      target="_blank"
    >
      View on Polygonscan
    </a>
  ) : null;
}

type Viewer = 'broker' | 'underwriter';

// The underwriter's name from their profile, or null until it loads or when it can't be read. A broker may not read
// profiles, so for a broker it is never asked.
function useUnderwriterName(uid: string | null, viewer: Viewer) {
  const service = useAuditPackService();
  const [name, setName] = useState<string | null>(null);
  useEffect(() => {
    if (uid === null || viewer === 'broker') {
      return;
    }
    let current = true;
    service.userName(uid).then(
      (found) => current && setName(found),
      () => {},
    );
    return () => {
      current = false;
    };
  }, [service, uid, viewer]);
  return name;
}

function DecodeView({ decode, viewer }: { decode: ChainDecode; viewer: Viewer }) {
  const { record, agent_calls: calls, audit_registry: registry, loan_note: loanNote, verification, network } = decode;
  const note = loanNote.note;
  const matches = (onChain: unknown, approved: unknown): Check =>
    approved === undefined || approved === null ? 'missing' : onChain === approved ? 'matches' : 'differs';
  const checks = note
    ? {
        amount: matches(note.principal_cents, record.principalCents),
        term: matches(note.term_months, record.termMonths),
        type: matches(note.loan_type_name, record.loanType),
      }
    : null;
  const verdict = verdictOf(decode, checks ? Object.values(checks) : []);
  const signedOff = typeof record.signedOffAt === 'string' ? formatDateTime(new Date(record.signedOffAt)) : null;
  const underwriterId = typeof record.underwriterId === 'string' && record.underwriterId !== '' ? record.underwriterId : null;
  const underwriterName = useUnderwriterName(underwriterId, viewer);
  const underwriter = underwriterId === null ? 'Not recorded' : underwriterName ?? 'An underwriter';
  const style = verdictStyle[verdict.tone];

  return (
    <div className="mt-4 space-y-6">
      <div className={`flex items-start gap-2 rounded-lg p-3 ${style.box}`}>
        <Icon shape={style.icon} />
        <div>
          <p className="font-semibold">{verdict.text}</p>
          <p className="mt-1 text-sm">{verdict.reason}</p>
        </div>
      </div>

      <section aria-label="Loan note">
        <h3 className="font-semibold">{note ? `Loan note #${note.token_id}` : 'Loan note'}</h3>
        {note && checks ? (
          <dl className="mt-1 divide-y divide-line/70">
            <Row check={checks.amount} label="Amount" value={formatEuro(note.principal_cents / 100)} />
            <Row label="Rate" value={`${(note.apr_bps / 100).toFixed(2)}%`} />
            <Row check={checks.term} label="Term" value={plural(+(note.term_months / 12).toFixed(1), 'year')} />
            <Row check={checks.type} label="Loan type" value={loanTypeLabel(note.loan_type_name)} />
            <Row label="Minted" value={at(note.minted_at)} />
          </dl>
        ) : (
          <p className="mt-1 text-sm text-muted">The blockchain holds no loan note for this loan file.</p>
        )}
        <ExplorerLink hash={loanNote.transaction.tx_hash} network={network} />
      </section>

      <section aria-label="Decision record">
        <h3 className="font-semibold">Decision record</h3>
        <dl className="mt-1 divide-y divide-line/70">
          <Row label="Decision" value={capitalise(text(record.decision))} />
          <Row label="Risk tier" value={text(record.riskTier)} />
          <Row label="Signed off by" value={signedOff ? `${underwriter}, ${signedOff}` : underwriter} />
          <Row
            label={`${plural(calls.length, 'AI agent report')} included`}
            value={calls.map((call) => capitalise(call.agent ?? 'unknown agent')).join(', ') || 'None'}
          />
        </dl>
        <p className="mt-2 text-sm leading-6 text-muted">
          A SHA-256 fingerprint of this record was stored on the blockchain when the loan note was minted; any later change to the record breaks the match.
        </p>
        <p className="mt-1 text-sm">
          {registry.stored_at === null ? 'Not recorded on the blockchain.' : `Fingerprint stored at mint, ${at(registry.stored_at)}`}
        </p>
        <ExplorerLink hash={registry.transaction?.tx_hash ?? null} network={network} />
      </section>

      <details className="group">
        <summary className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-lg font-medium text-pine hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-pine">
          <svg aria-hidden="true" className="h-4 w-4 transition-transform duration-200 group-open:rotate-90" fill="none" viewBox="0 0 16 16">
            <path d="M6 3.5 10.5 8 6 12.5" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.75" />
          </svg>
          Technical details
        </summary>
        <dl className="mt-2 space-y-3 rounded-xl border border-line bg-surface p-4">
          {[
            ['Network', `${network} (chain ${decode.chain_id})`],
            ['Loan note transaction', loanNote.transaction.tx_hash],
            ['Decision record transaction', registry.transaction?.tx_hash ?? 'None'],
            ['Fingerprint of the record now', `0x${bare(verification.computed_hash)}`],
            ['Fingerprint on the blockchain', registry.hash ?? 'None'],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="text-sm text-muted">{label}</dt>
              <dd className="font-mono text-sm break-all">{value}</dd>
            </div>
          ))}
        </dl>
      </details>
    </div>
  );
}

// "Check on the blockchain" on a loan file with a minted note: what was recorded, in an underwriter's terms.
// al-core is asked only when the section is first opened; a 404 means it has no chain decode for this loan file yet.
export function ChainDecodePanel({ applicationId, viewer }: { applicationId: string; viewer: Viewer }) {
  const service = useAuditPackService();
  const [state, setState] = useState<DecodeState>({ status: 'closed' });
  const [open, setOpen] = useState(false);
  const panelId = useId();

  function load() {
    setState({ status: 'loading' });
    service.chainDecode(applicationId).then(
      (decode) => setState({ status: 'ready', decode }),
      (failure: unknown) =>
        setState(
          failure instanceof ApiError && failure.status === 404
            ? { status: 'unavailable' }
            : { status: 'failed', message: chainDecodeFailureMessage(failure) },
        ),
    );
  }

  function toggle() {
    if (!open && state.status === 'closed') {
      load();
    }
    setOpen(!open);
  }

  return (
    <div className="mt-5 border-t border-line/70 pt-4">
      <button aria-controls={panelId} aria-expanded={open} className="btn btn-secondary" onClick={toggle} type="button">
        Check on the blockchain
      </button>
      {open ? (
        <div id={panelId}>
          {state.status === 'loading' ? (
            <p aria-live="polite" className="mt-4 text-sm text-muted" role="status">
              Reading the blockchain…
            </p>
          ) : state.status === 'unavailable' ? (
            <p className="mt-4 text-sm text-muted">The blockchain check isn't available for this loan file.</p>
          ) : state.status === 'failed' ? (
            <div className="mt-4 rounded-lg bg-danger-soft p-3 text-sm text-error [overflow-wrap:anywhere]" role="alert">
              <p>{state.message}</p>
              <button className="btn btn-secondary mt-3" onClick={load} type="button">
                Try again
              </button>
            </div>
          ) : state.status === 'ready' ? (
            <DecodeView decode={state.decode} viewer={viewer} />
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
