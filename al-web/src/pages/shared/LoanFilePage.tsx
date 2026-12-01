import { useContext, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router';
import { PortalHeader } from '../../components/PortalHeader';
import { LoanFileSkeleton } from './LoanFileSkeleton';
import { StatusBadge } from '../../components/StatusBadge';
import { AuditPackActions } from '../../components/lending/AuditPackActions';
import { CommitteeConsole } from '../../components/lending/CommitteeConsole';
import { DtiBreakdown } from '../../components/lending/DtiBreakdown';
import { Figure, PENDING } from '../../components/lending/Figure';
import { HelocCollateral } from '../../components/lending/HelocCollateral';
import { MortgageCollateral } from '../../components/lending/MortgageCollateral';
import { LoanNotePanel } from '../../components/lending/LoanNotePanel';
import { MessageBorrower } from '../../components/messaging/MessageBorrower';
import { SignOffPanel, decisionLabels } from '../../components/lending/SignOffPanel';
import type { DecisionResult } from '../../services/decisionService';
import { KeyFigures } from '../../components/lending/KeyFigures';
import { StatusTimeline } from '../../components/lending/StatusTimeline';
import { ValuationBreakdown, hasStoredValuation } from '../../components/lending/ValuationBreakdown';
import { LoanFileServiceContext, useLoanFile, type LoanFileState } from '../../context/LoanFileContext';
import { useSettlementService } from '../../context/SettlementContext';
import { ApiError } from '../../services/apiClient';
import { mintFailureMessage } from '../../services/settlementService';
import {
  loanFileRiskTier,
  type LoanFileApplication,
  type LoanFileReview,
  type MintLog,
} from '../../services/loanFileService';
import { formatDate, formatEuro, formatPercent, loanTypeLabel } from '../../utils/formatters';
import { INVALID_RISK_TIER, applicationLtvBand, formatLtv, NO_LTV, NO_LTV_FIGURE } from '../underwriter/pipelineGroups';

// An admin reads any application's file, with every control that acts on it left out.
export type LoanFileViewer = 'broker' | 'underwriter' | 'admin';

interface LoanFilePageProps {
  viewer: LoanFileViewer;
}

interface Fact {
  label: string;
  unit?: string;
  value: string | null;
  mono?: boolean;
}

const backLinkClass =
  'group inline-flex min-h-11 items-center gap-2 font-medium text-pine underline-offset-4 hover:underline';
const sectionClass = 'card';

// Blocks of the file settle in one after another; reduced motion switches the animation off.
function stagger(step: number) {
  return { animationDelay: `${step * 70}ms` };
}

function euro(value: number | null) {
  return value === null ? null : formatEuro(value);
}

function count(value: number | null, unit = '') {
  return value === null ? null : `${new Intl.NumberFormat('en-IE').format(value)}${unit}`;
}

function date(value: Date | null) {
  return value === null ? null : formatDate(value);
}

function FactList({ facts }: { facts: Fact[] }) {
  return (
    <dl className="mt-3 divide-y divide-line/70">
      {facts.map(({ label, unit, value, mono }) => (
        <div className="flex items-baseline justify-between gap-4 py-2.5" key={label}>
          <dt className="min-w-0 text-sm text-muted">
            {label}
            {unit ? <span>, {unit}</span> : null}
          </dt>
          <dd className="max-w-[62%] text-right break-words tabular-nums">
            <Figure mono={mono} value={value} />
          </dd>
        </div>
      ))}
    </dl>
  );
}

function FactSection({ title, facts }: { title: string; facts: Fact[] }) {
  return (
    <section aria-label={title} className={sectionClass}>
      <h2 className="card-title">{title}</h2>
      <FactList facts={facts} />
    </section>
  );
}

function decisionText(application: LoanFileApplication) {
  const { decision } = application;

  if (decision === null) {
    return 'Not decided yet';
  }

  if (decision.outcome === null || decision.outcome === 'invalid') {
    return null;
  }

  const outcome = decision.outcome === 'approved' ? 'Approved' : 'Declined';

  return decision.decidedAt ? `${outcome} on ${formatDate(decision.decidedAt)}` : outcome;
}

function riskTierText(application: LoanFileApplication, review: LoanFileReview) {
  const tier = loanFileRiskTier(application, review);

  return tier === 'invalid' ? INVALID_RISK_TIER : tier;
}

function ltvText(application: LoanFileApplication) {
  const figure = formatLtv(application.ltvPct);

  return figure === NO_LTV_FIGURE ? null : figure;
}

function ltvBandText(application: LoanFileApplication) {
  // Only a stored band is shown here; the queue's valuation fallback is not a stored figure.
  if (application.ltvBand == null) {
    return null;
  }

  const band = applicationLtvBand({ ...application, riskTier: application.riskTier ?? null });

  return band === NO_LTV ? null : band;
}

const notReadyMessages = {
  loading: {
    heading: 'Loading the loan file',
    detail: 'Fetching the application.',
  },
  'not-found': {
    heading: 'Application not found',
    detail: 'There is no application with this ID.',
  },
  error: {
    heading: 'The loan file could not be loaded',
    detail: 'The connection to the application failed. Reload the page to try again.',
  },
};

// A broker is refused for another broker's application and for one that does not exist, so the
// broker's message does not say which; an underwriter can read every application.
const forbiddenMessages: Record<LoanFileViewer, { heading: string; detail: string }> = {
  broker: {
    heading: 'Application not available',
    detail: 'This application is not available to your account, or it does not exist.',
  },
  underwriter: {
    heading: 'You are not allowed to read this application',
    detail: 'Your account is not allowed to read this application. Ask an administrator to check your access.',
  },
  admin: {
    heading: 'You are not allowed to read this application',
    detail: 'This account is not allowed to read applications. Check that it has the admin role.',
  },
};

function NotReady({ state, viewer }: { state: Exclude<LoanFileState, { status: 'ready' }>; viewer: LoanFileViewer }) {
  const { heading, detail } =
    state.status === 'forbidden' ? forbiddenMessages[viewer] : notReadyMessages[state.status];

  if (state.status === 'loading') {
    return (
      <section aria-busy="true" aria-live="polite">
        <h1 className="sr-only">{heading}</h1>
        <p className="sr-only">{detail}</p>
        <LoanFileSkeleton />
      </section>
    );
  }

  return (
    <section
      aria-live="polite"
      className={sectionClass}
    >
      <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{heading}</h1>
      <p className="mt-2 leading-7 text-muted">{detail}</p>
    </section>
  );
}

interface LoanFileProps {
  application: LoanFileApplication;
  review: LoanFileReview;
  viewer: LoanFileViewer;
}

function LoanFile({ application, review, viewer }: LoanFileProps) {
  const { property } = application;
  const heloc = application.loanType === 'heloc';
  const valuationStored = hasStoredValuation(review);
  // While the review loads, keep the split so Collateral does not jump from full width when the valuation arrives.
  const split = valuationStored || review.state === 'pending';

  return (
    <>
      <header className="animate-rise">
        <p className="eyebrow">Loan file</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">
          {application.borrowerName ?? 'Borrower name unavailable'}
        </h1>
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
          <span className="font-mono text-sm text-neutral-text">{application.id}</span>
          <StatusBadge status={application.status} />
          <span className="text-sm text-muted">
            {loanTypeLabel(application.loanType) ?? 'Loan type unavailable'}
          </span>
        </div>
      </header>

      <div className="mt-8 animate-rise" style={stagger(1)}>
        <StatusTimeline
          declined={application.decision?.outcome === 'declined'}
          minted={application.loanNote != null}
          status={application.status}
        />
      </div>

      <div className="mt-8 animate-rise" style={stagger(2)}>
        <KeyFigures
          figures={[
            { label: heloc ? 'Credit limit requested' : 'Amount requested', value: euro(application.loanAmountEur) },
            {
              // The figure is the loan over the model estimate, not a formal valuation (the Collateral card says the same).
              label: heloc ? 'Combined LTV' : 'Indicative LTV',
              value: ltvText(application),
              note: heloc ? null : ltvBandText(application),
            },
            {
              label: 'Stressed DTI',
              value:
                review.state === 'pending'
                  ? PENDING
                  : review.state === 'available' && review.stressTest?.stressedDtiPct != null
                    ? formatPercent(review.stressTest.stressedDtiPct)
                    : null,
              note: review.state === 'available' ? review.stressTest?.dtiBand ?? null : null,
            },
            {
              label: 'Risk tier',
              value: riskTierText(application, review),
              // The scale note only makes sense next to an actual tier.
              note: /^[A-D]$/.test(riskTierText(application, review) ?? '') ? 'of A to D' : null,
            },
          ]}
        />
      </div>

      {/* With no valuation stored, the Valuation card collapses to one line and Collateral takes the full row.
          A pending review keeps the split, with the slim loading line inside the Valuation card. */}
      <div
        className={`mt-5 grid animate-rise gap-5 lg:grid-cols-12 ${valuationStored ? '[&>div>section]:h-full' : ''}`}
        style={stagger(3)}
      >
        <div className={`min-w-0 ${split ? 'lg:col-span-5' : 'lg:col-span-12'}`}>
          {heloc ? (
            <HelocCollateral
              application={application}
              policyGate={
                review.state === 'available' ? review.policyGate : review.state === 'absent' ? null : review.state === 'pending' ? PENDING : undefined
              }
            />
          ) : (
            <MortgageCollateral application={application} review={review} />
          )}
        </div>
        <div className={`min-w-0 ${split ? 'lg:col-span-7' : 'lg:col-span-12'}`}>
          <ValuationBreakdown application={application} review={review} />
        </div>
      </div>

      <div className="mt-5 animate-rise" style={stagger(4)}>
        <DtiBreakdown application={application} review={review} />
      </div>
      {/* Team decision (AL-333, 23 Nov): the committee's votes and reasoning are for underwriters, not brokers, who keep
          the outcome and conditions shown elsewhere on the file. Read-only admins (AL-337, 24 Nov) read it too, without
          its controls. Named viewers only, so a new viewer does not see it by default. */}
      {viewer === 'underwriter' || viewer === 'admin' ? (
        <CommitteeConsole
          affordability={{ review }}
          applicationId={application.id}
          readOnly={viewer === 'admin'}
        />
      ) : null}

      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        <FactSection
          facts={[
            { label: 'Name', value: application.borrowerName ?? null, mono: false },
            {
              label: 'Applicants',
              value: application.applicants === null ? null : application.applicants === 'joint' ? 'Joint' : 'Single',
              mono: false,
            },
            // Combined for a joint application: the form collects one household figure.
            { label: 'Gross income', unit: 'per year, combined', value: euro(application.grossIncomeAnnualEur) },
            { label: 'Existing debt repayments', unit: 'per month', value: euro(application.monthlyDebtsEur) },
            { label: 'Take-home pay', unit: 'per month', value: euro(application.monthlyTakeHomeEur) },
            { label: 'Living costs', unit: 'per month', value: euro(application.monthlyLivingCostsEur) },
          ]}
          title="Borrower"
        />
        <FactSection
          facts={[
            { label: heloc ? 'Credit limit requested' : 'Amount requested', value: euro(application.loanAmountEur) },
            { label: 'Term', value: count(application.termYears, ' years') },
            { label: 'Offered rate', unit: 'per year', value: application.aprPct === null ? null : formatPercent(application.aprPct) },
            ...(heloc
              ? [{ label: 'Existing mortgage balance', value: euro(application.existingMortgageBalanceEur) }]
              : []),
            { label: heloc ? 'Combined LTV' : 'Valuation LTV', value: ltvText(application) },
            ...(heloc ? [] : [{ label: 'Stored LTV band', unit: 'asking price', value: ltvBandText(application) }]),
            { label: 'Risk tier', value: riskTierText(application, review) },
            { label: 'Submitted', value: date(application.submittedAt), mono: false },
            { label: 'Updated', value: date(application.updatedAt), mono: false },
            { label: 'Decision', value: decisionText(application), mono: false },
          ]}
          title="Loan"
        />
        <FactSection
          facts={[
            { label: 'Address', value: [property.addressLine1, property.addressLine2].filter(Boolean).join(', ') || null, mono: false },
            { label: 'Eircode', value: property.eircode },
            { label: 'County', value: property.county, mono: false },
            { label: 'Property type', value: property.propertyType, mono: false },
            { label: 'Bedrooms', value: count(property.bedrooms) },
            { label: 'Floor area', value: count(property.floorAreaSqm, ' m²') },
            { label: 'BER rating', value: property.berRating },
            ...(heloc ? [] : [{ label: 'Asking price', value: euro(property.askingPriceEur) }]),
          ]}
          title="Property"
        />
      </div>
    </>
  );
}

// The load balancer cuts a request off after 60 s while al-core keeps minting: the reply is a 504 or a dropped connection.
function cutOffByGateway(error: unknown) {
  return error instanceof ApiError && (error.kind === 'network' || error.status === 504);
}

// A real mint waits on two chain receipts of up to 60 s each. A running log this page has seen no change in for this
// long has stopped, for example because al-core restarted or its last write failed. Measured on the browser's own
// clock, so a browser clock that is off does not matter. Minting again is safe: al-core's mint is idempotent.
const MINT_LOG_STALL_MS = 5 * 60_000;
// A running log whose last server time is this much older than the browser clock was already dead when the page
// opened. No browser clock is an hour off, so comparing the two clocks is safe at this size.
const MINT_LOG_ABANDONED_MS = 60 * 60_000;

// The stored log, with the browser time this page last saw it change.
interface SeenMintLog { log: MintLog; seenAt: number }

function sameProgress(a: MintLog, b: MintLog) {
  return a.status === b.status && a.lines.length === b.lines.length &&
    (a.startedAt?.getTime() ?? null) === (b.startedAt?.getTime() ?? null);
}

function mintLogStalled({ log, seenAt }: SeenMintLog, now: number) {
  const lastActivity = log.lines.at(-1)?.at ?? log.startedAt;
  return now - seenAt >= MINT_LOG_STALL_MS || now - (lastActivity?.getTime() ?? 0) > MINT_LOG_ABANDONED_MS;
}

function shortTxHash(hash: string) {
  return hash.length > 14 ? `${hash.slice(0, 8)}…${hash.slice(-6)}` : hash;
}

// al-core's mint progress, newest last. The newest line of a running mint carries the pending dot.
function MintProgress({ log, running }: { log: MintLog; running: boolean }) {
  return (
    <div aria-label="Mint progress" className="mt-4" role="log">
      <ol className="space-y-2 border-l-2 border-line pl-4">
        {log.lines.map((line, index) => {
          const pending = running && index === log.lines.length - 1;
          return (
            <li className="flex min-w-0 gap-3" key={`${index}-${line.step}`}>
              <time className="shrink-0 font-mono text-sm text-muted tabular-nums" dateTime={line.at.toISOString()}>
                {line.at.toLocaleTimeString('en-IE')}
              </time>
              <span className="min-w-0 [overflow-wrap:anywhere]">
                {line.text}
                {line.txHash ? (
                  <span className="ml-2 font-mono text-sm text-muted" title={line.txHash}>{shortTxHash(line.txHash)}</span>
                ) : null}
                {pending ? (
                  <span className="ml-2 inline-flex items-center gap-1.5 align-middle text-sm text-pine">
                    <span aria-hidden="true" className="h-2 w-2 animate-pulse rounded-full bg-brass-ink" />
                    <span className="sr-only">In progress</span>
                  </span>
                ) : null}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function ReadyLoanFile({ application, review, viewer }: {
  application: LoanFileApplication;
  review: LoanFileReview;
  viewer: LoanFileViewer;
}) {
  // Keep the receipt outside the panel: Firestore can remove the controls before HTTP returns.
  const [recorded, setRecorded] = useState<DecisionResult | null>(null);
  const settlement = useSettlementService();
  const loanFiles = useContext(LoanFileServiceContext);
  // 'following': the request was cut off by the gateway while the log says the mint is still running.
  const [mintState, setMintState] = useState<'idle' | 'pending' | 'following' | 'confirmed' | 'failed'>('idle');
  const [mintError, setMintError] = useState<string | null>(null);
  const [storedLog, setStoredLog] = useState<SeenMintLog | null>(null);
  // The startedAt of a finished log that was on screen when Mint was clicked: that log is the last attempt's, not this one's.
  const [staleStart, setStaleStart] = useState<number | null>(null);
  const submitting = useRef(false);
  // Set when the gateway cut off the last attempt: a log arriving afterwards can still say how it went.
  const cutOff = useRef(false);
  const [now, setNow] = useState(Date.now);
  const active = useRef(true);
  const shownLog = storedLog && (storedLog.log.startedAt?.getTime() ?? null) !== staleStart ? storedLog : null;
  const mintLog = shownLog?.log ?? null;
  const logRunning = shownLog?.log.status === 'running' && !mintLogStalled(shownLog, now);
  const logStalled = mintLog?.status === 'running' && !logRunning;
  const latest = useRef({ application, viewer, mintLog, logRunning });
  latest.current = { application, viewer, mintLog, logRunning };
  const watchLog = viewer === 'underwriter' && !application.loanNote;

  useEffect(() => {
    active.current = true;
    return () => { active.current = false; };
  }, []);

  useEffect(() => (watchLog
    ? loanFiles.watchMintLog(application.id, (log) => {
      const seenAt = Date.now();
      setStoredLog((previous) => (log === null ? null
        : { log, seenAt: previous && sameProgress(previous.log, log) ? previous.seenAt : seenAt }));
    })
    : undefined), [loanFiles, application.id, watchLog]);

  // Re-check a running log for a stall while the page stays open, as a stalled log sends no new snapshot.
  useEffect(() => {
    if (mintLog?.status !== 'running') return undefined;
    const timer = setInterval(() => setNow(Date.now()), 15_000);
    return () => clearInterval(timer);
  }, [mintLog?.status]);

  // After a gateway cut-off only the log can say how the mint ended. The application listener brings the note in.
  useEffect(() => {
    if (!mintLog) {
      // The listener dropped out (a refused read or an error) while following: only a retry can move the page on.
      if (mintState === 'following') {
        submitting.current = false;
        setMintError('Lost track of the mint. Check the loan file, or try again.');
        setMintState('failed');
      }
      return;
    }
    // The cut-off came before this attempt's log said it failed: the log's reason replaces the connection error.
    if (mintState === 'failed' && cutOff.current && mintLog.status === 'failed') {
      if (mintLog.error) setMintError(mintLog.error);
      return;
    }
    // The cut-off came before this attempt's first log write: the error shown so far gives way to the log.
    if (mintState === 'failed' && cutOff.current && (logRunning || mintLog.status === 'done')) {
      submitting.current = true;
      setMintError(null);
      setMintState(logRunning ? 'following' : 'confirmed');
      return;
    }
    if (mintState !== 'following' || logRunning) return;
    if (mintLog.status === 'done') {
      setMintState('confirmed');
      return;
    }
    submitting.current = false;
    if (logStalled) {
      setMintState('idle');
      return;
    }
    setMintError(mintLog.error ?? 'Could not mint the loan note. Please try again.');
    setMintState('failed');
  }, [mintState, mintLog, logRunning, logStalled]);

  async function mint(approval?: DecisionResult) {
    const current = latest.current;
    const approvedResponse = approval?.id === current.application.id &&
      approval.status === 'Underwriter Approved' && approval.decision.outcome === 'approved';
    const eligible = current.application.status === 'Underwriter Approved' ||
      (current.application.status === 'AI Deliberated' && approvedResponse);
    if (!active.current || submitting.current || current.viewer !== 'underwriter' ||
        current.application.loanNote || !eligible) {
      return;
    }
    // Lock before React renders disabled=true; keep it after success while the listener catches up.
    submitting.current = true;
    setMintState('pending');
    setMintError(null);
    cutOff.current = false;
    // A finished or stalled log belongs to an earlier attempt; al-core overwrites it when this one starts.
    if (current.mintLog && !current.logRunning) setStaleStart(current.mintLog.startedAt?.getTime() ?? null);
    try {
      await settlement.mint(current.application.id);
      if (active.current) setMintState('confirmed');
    } catch (error) {
      if (!active.current) {
        submitting.current = false;
        return;
      }
      const log = latest.current.mintLog;
      if (cutOffByGateway(error) && log?.status === 'done') {
        setMintState('confirmed');
        return;
      }
      if (cutOffByGateway(error) && log?.status === 'running') {
        setMintState('following');
        return;
      }
      submitting.current = false;
      cutOff.current = cutOffByGateway(error);
      setMintError(log?.status === 'failed' && log.error ? log.error : mintFailureMessage(error));
      setMintState('failed');
    }
  }

  function onRecorded(result: DecisionResult) {
    if (!active.current) return;
    setRecorded(result);
    if (result.decision.outcome === 'approved' && result.status === 'Underwriter Approved') {
      void mint(result);
    }
  }

  const canMint = application.status === 'Underwriter Approved' ||
    (application.status === 'AI Deliberated' && recorded?.status === 'Underwriter Approved' &&
      recorded.decision.outcome === 'approved');

  // A finished log only shows for the attempt on screen; a running or stalled one shows after a refresh too.
  const showLog = mintLog !== null && mintLog.lines.length > 0 && (mintLog.status === 'running' || mintState !== 'idle');

  return (
    <>
      <LoanFile application={application} review={review} viewer={viewer} />
      {recorded ? (
        <p className="mt-5 rounded-xl border border-success/20 bg-success-soft px-5 py-4 font-medium text-success" role="status">
          Decision recorded: {decisionLabels[recorded.decision.outcome]}. Saved status: {recorded.status}.
        </p>
      ) : null}
      {viewer === 'underwriter' && application.status === 'AI Deliberated' && !recorded ? (
        <SignOffPanel
          applicationId={application.id}
          borrowerName={application.borrowerName ?? null}
          onRecorded={onRecorded}
          policyGate={review.state === 'available' ? review.policyGate : null}
        />
      ) : null}
      {viewer === 'underwriter' && !application.loanNote &&
        (canMint || mintState === 'confirmed' || mintState === 'following' || logRunning) ? (
        <section aria-label="Mint loan note" className={`mt-5 ${sectionClass}`}>
          <h2 className="card-title">Mint loan note</h2>
          {showLog ? <MintProgress log={mintLog} running={logRunning} /> : null}
          {mintState === 'following' ? (
            <p aria-live="polite" className="mt-4 text-muted" role="status">Still minting, following the log</p>
          ) : mintState === 'pending' && !showLog ? (
            <p aria-live="polite" className="mt-4 flex items-center gap-3 text-muted" role="status">
              <span
                aria-hidden="true"
                className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-line border-t-pine"
              />
              Minting…
            </p>
          ) : mintState === 'confirmed' ? (
            <p aria-live="polite" className="mt-4 font-medium text-success" role="status">
              Loan note minted. Waiting for the loan file to update…
            </p>
          ) : null}
          {mintError ? (
            <p className="mt-4 rounded-lg bg-danger-soft p-3 text-error" role="alert">
              {showLog && mintLog.lines.some((line) => line.text === mintError)
                ? 'The mint stopped. The reason is in the log above.'
                : mintError}
            </p>
          ) : null}
          {logStalled && mintState === 'idle' ? (
            <p className="mt-4 text-muted" role="status">The last mint stopped responding. Minting again is safe.</p>
          ) : null}
          {canMint && mintState !== 'confirmed' ? (
            <button
              className="btn btn-primary mt-4"
              disabled={mintState === 'pending' || mintState === 'following' || logRunning}
              onClick={() => void mint(recorded ?? undefined)}
              type="button"
            >
              {mintState === 'failed' || logStalled ? 'Retry mint' : 'Mint loan note'}
            </button>
          ) : null}
        </section>
      ) : null}
      {application.loanNote ? (
        <>
          <LoanNotePanel
            auditTxHash={application.auditTxHash}
            loanType={application.loanType}
            note={application.loanNote}
          />
          {/* al-core serves the audit pack to underwriters and brokers only. */}
          {viewer === 'admin' ? null : <AuditPackActions applicationId={application.id} viewer={viewer} />}
        </>
      ) : null}
      {viewer === 'underwriter' && application.status !== 'Draft' ? (
        <MessageBorrower applicationId={application.id} borrowerName={application.borrowerName ?? null} />
      ) : null}
    </>
  );
}

// One application's file. Underwriters read any application; brokers read only their own
// clients', and see the same file with no decision or stress controls. Admins read any, and act on none.
export function LoanFilePage({ viewer }: LoanFilePageProps) {
  const { applicationId } = useParams();
  const state = useLoanFile(applicationId);
  const borrowerId = state.status === 'ready' ? state.application.borrowerId : null;
  const back =
    viewer === 'underwriter'
      ? { to: '/underwriter/pipeline', label: 'Back to the pipeline' }
      : viewer === 'admin'
        ? { to: '/admin/business/applications', label: 'Back to the applications' }
        : borrowerId
        ? { to: `/broker/clients/${encodeURIComponent(borrowerId)}`, label: 'Back to the client file' }
        : { to: '/broker/clients', label: 'Back to my clients' };

  return (
    <div className="min-h-screen bg-oat text-ink">
      <PortalHeader />

      <main className="mx-auto w-full max-w-6xl px-4 pt-6 pb-16 sm:px-6 sm:pt-8">
        <Link className={backLinkClass} to={back.to}>
          <svg
            aria-hidden="true"
            className="h-4 w-4 transition-transform duration-200 group-hover:-translate-x-0.5"
            fill="none"
            viewBox="0 0 16 16"
          >
            <path d="M9.5 3.5 5 8l4.5 4.5" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.75" />
          </svg>
          {back.label}
        </Link>

        <div className="mt-4">
          {state.status === 'ready' ? (
            <ReadyLoanFile
              application={state.application}
              key={state.application.id}
              review={state.review}
              viewer={viewer}
            />
          ) : (
            <NotReady state={state} viewer={viewer} />
          )}
        </div>
      </main>
    </div>
  );
}
