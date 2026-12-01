import { doc, onSnapshot, type DocumentData, type FirestoreError } from 'firebase/firestore';
import {
  RISK_TIERS,
  readDate,
  readNumber,
  readString,
  toApplicationSummary,
  type ApplicationSummary,
  type RiskTier,
  type StoredField,
} from './clientsService';
import { db } from './firebase';

export const APPLICANT_TYPES = ['single', 'joint'] as const;
export type ApplicantType = (typeof APPLICANT_TYPES)[number];

export const AFFORDABILITY_BANDS = ['Comfortable', 'Caution', 'Adverse'] as const;
export type AffordabilityBand = (typeof AFFORDABILITY_BANDS)[number];

export const DECISION_OUTCOMES = ['approved', 'declined'] as const;
export type DecisionOutcome = (typeof DECISION_OUTCOMES)[number];

// The stress margin shown on the stressed column until a stored margin replaces it.
export const DEFAULT_STRESS_MARGIN_PCT = 2;

export interface LoanFileProperty {
  addressLine1: string | null;
  addressLine2: string | null;
  eircode: string | null;
  county: string | null;
  propertyType: string | null;
  bedrooms: number | null;
  floorAreaSqm: number | null;
  berRating: string | null;
  askingPriceEur: number | null;
}

export interface LoanFileDecision {
  // Invalid marks a stored outcome outside the two agreed values.
  outcome: DecisionOutcome | 'invalid' | null;
  // The underwriter who signed it off (SCHEMA.md decision map).
  underwriterId: string | null;
  decidedAt: Date | null;
}

export interface LoanNote {
  tokenId: string;
  contractAddress: string;
  txHash: string;
  auditHash: string;
  network: string | null;
  mintedAt: Date;
  // Written by al-core when the loan is closed; null while the note is open.
  closedAt: Date | null;
  closeTxHash: string | null;
  // A close field is stored but cannot be read: the note itself is still shown, the close record is not trusted.
  closeUnreadable: boolean;
}

// Every figure is null when it is missing or unusable, so the page can say "Unavailable"
// instead of showing 0 or a made-up value.
export interface LoanFileApplication extends ApplicationSummary {
  borrowerId: string | null;
  brokerId: string | null;
  applicants: ApplicantType | null;
  grossIncomeAnnualEur: number | null;
  monthlyDebtsEur: number | null;
  monthlyTakeHomeEur: number | null;
  monthlyLivingCostsEur: number | null;
  termYears: number | null;
  aprPct: number | null;
  dtiPct: number | null;
  existingMortgageBalanceEur: number | null;
  estimatedValueEur: number | null;
  purchaseLtvPct: number | null;
  property: LoanFileProperty;
  createdAt: Date | null;
  submittedAt: Date | null;
  decision: LoanFileDecision | null;
  loanNote: LoanNote | null;
  auditTxHash: string | null;
}

// applications/{id}/review/underwriting dtiBreakdown, monthly euro figures at the offered rate.
// Income is combined for a joint application: there is no per-applicant figure.
export interface DtiBreakdown {
  incomeMonthlyEur: number | null;
  takeHomeMonthlyEur: number | null;
  existingDebtsMonthlyEur: number | null;
  livingCostsMonthlyEur: number | null;
  newRepaymentMonthlyEur: number | null;
  // Debt to income at the offered rate, rewritten with the rest of this map at every run's calculations step
  // (application.dtiPct is only rewritten when a run completes).
  dtiPct: number | null;
}

// The stressed half of the same dtiBreakdown map. The two bands are set on the stressed figures.
export interface StressTest {
  stressMarginPct: number | null;
  benchmarkRatePct: number | null;
  stressedRatePct: number | null;
  // The month the benchmark rate is from, stored as YYYY-MM.
  rateDate: string | null;
  stressedRepaymentMonthlyEur: number | null;
  stressedDtiPct: number | null;
  surplusMonthlyEur: number | null;
  stressedSurplusMonthlyEur: number | null;
  dtiBand: AffordabilityBand | null;
  surplusBand: AffordabilityBand | null;
}

export type ValuationDetail =
  | { state: 'missing' }
  | {
      state: 'available';
      estimatedValueEur: number | null;
      displayEstimateEur: number | null;
      askingPriceGap: number | null;
      priceNeedsReview: boolean | null;
      modelVersion: string | null;
      supportWarnings: string[];
      breakdown:
        | { state: 'unavailable' }
        | {
            state: 'available';
            baselineEur: number;
            contributions: { feature: string; value: string | number | null; eur: number }[];
            discrepancyEur: number | null;
          };
    };

export const AI_RECOMMENDATIONS = ['Approve', 'Conditionally Approve', 'Decline'] as const;
export type AiRecommendation = (typeof AI_RECOMMENDATIONS)[number];

export interface PolicyGate {
  effective: AiRecommendation | null;
  original: AiRecommendation | null;
  conditions: string[];
  breaches: string[];
}

export type LoanFileReview =
  | { state: 'pending' }
  | {
      state: 'available';
      riskTier: RiskTier | null;
      policyGate: PolicyGate | null;
      dtiBreakdown: DtiBreakdown;
      stressTest: StressTest;
      valuation: ValuationDetail;
    }
  // The underwriter's read answered and there is no review document yet.
  | { state: 'absent' }
  // Refused or failed. A broker is refused for a review that does not exist, so the two are one state.
  | { state: 'unavailable' };

export type LoanFileUpdate =
  | { status: 'not-found' }
  | { status: 'ready'; application: LoanFileApplication; review: LoanFileReview };

export type LoanFileError = 'forbidden' | 'unavailable';
export type LoanFileListener = (update: LoanFileUpdate) => void;
export type LoanFileErrorListener = (error: LoanFileError) => void;

// al-core's progress record of one mint, `applications/{id}/audit/mintLog`, in the order it writes the steps.
export const MINT_STEPS = [
  'started', 'audit_hashed', 'audit_sent', 'audit_confirmed', 'audit_already_anchored',
  'note_sent', 'note_confirmed', 'note_already_minted', 'funded', 'failed',
] as const;
export type MintStep = (typeof MINT_STEPS)[number];
export const MINT_LOG_STATUSES = ['running', 'done', 'failed'] as const;
export type MintLogStatus = (typeof MINT_LOG_STATUSES)[number];
export interface MintLogLine { at: Date; step: MintStep; text: string; txHash: string | null }
export interface MintLog { status: MintLogStatus; startedAt: Date | null; lines: MintLogLine[]; error: string | null }
// Null while there is no readable log: not written yet, refused, or not a mint log.
export type MintLogListener = (log: MintLog | null) => void;

export interface LoanFileService {
  subscribeToLoanFile(
    applicationId: string,
    listener: LoanFileListener,
    onError: LoanFileErrorListener,
  ): () => void;
  watchMintLog(applicationId: string, listener: MintLogListener): () => void;
}

// Money, counts and rates cannot be negative; a negative stored value is treated as unusable.
function readAmount(value: unknown) {
  const number = readNumber(value);

  return number !== null && number >= 0 ? number : null;
}

function readOneOf<T>(value: unknown, allowed: readonly T[]): T | null {
  return allowed.find((entry) => entry === value) ?? null;
}

function readMap(value: unknown): DocumentData {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as DocumentData) : {};
}

function readDecision(value: unknown): LoanFileDecision | null {
  if (value == null) {
    return null;
  }

  const decision = readMap(value);

  return {
    outcome:
      decision.outcome == null ? null : readOneOf(decision.outcome, DECISION_OUTCOMES) ?? 'invalid',
    underwriterId: readString(decision.underwriterId),
    decidedAt: readDate(decision.decidedAt),
  };
}

function readNonEmptyString(value: unknown): string | null {
  return typeof value === 'string' && value.trim() ? value : null;
}

function readLoanNote(value: unknown): LoanNote | null {
  const note = readMap(value);
  const tokenId = readNonEmptyString(note.tokenId);
  const contractAddress = readNonEmptyString(note.contractAddress);
  const txHash = readNonEmptyString(note.txHash);
  const auditHash = readNonEmptyString(note.auditHash);
  const network = readNonEmptyString(note.network);
  const mintedAt = readDate(note.mintedAt);
  const closedAt = readDate(note.closedAt);
  const closeTxHash = readNonEmptyString(note.closeTxHash);

  // Only network is optional on older notes. Preserve identifiers exactly as stored.
  if (!tokenId || !contractAddress || !txHash || !auditHash || !mintedAt ||
      (note.network != null && network === null)) {
    return null;
  }
  // A malformed close field must not hide the minted note: keep the note and flag the close record instead.
  const closeUnreadable = (note.closedAt != null && closedAt === null) || (note.closeTxHash != null && closeTxHash === null);
  return { tokenId, contractAddress, txHash, auditHash, network, mintedAt, closedAt, closeTxHash, closeUnreadable };
}

// A line with an unknown step, an unreadable time or no text is dropped; the rest of the log still shows.
function readMintLogLine(value: unknown): MintLogLine[] {
  const line = readMap(value);
  const step = readOneOf(line.step, MINT_STEPS);
  const text = readNonEmptyString(line.text);
  const at = typeof line.at === 'string' ? new Date(line.at) : null;
  if (!step || !text || !at || Number.isNaN(at.getTime())) return [];
  return [{ at, step, text, txHash: readNonEmptyString(line.txHash) }];
}

export function toMintLog(data: DocumentData): MintLog | null {
  const status = readOneOf(data.status, MINT_LOG_STATUSES);
  if (!status) return null;
  return {
    status,
    startedAt: readDate(data.startedAt),
    lines: Array.isArray(data.lines) ? data.lines.flatMap(readMintLogLine) : [],
    error: readNonEmptyString(data.error),
  };
}

export function toLoanFileApplication(id: string, data: DocumentData): LoanFileApplication {
  const property = readMap(data.property);

  return {
    ...toApplicationSummary(id, data),
    loanAmountEur: readAmount(data.loanAmountEur),
    ltvPct: readAmount(data.ltvPct),
    purchaseLtvPct: readAmount(data.purchaseLtvPct),
    borrowerId: readString(data.borrowerId),
    brokerId: readString(data.brokerId),
    applicants: readOneOf(data.applicants, APPLICANT_TYPES),
    // Yearly, as SCHEMA.md stores it. The monthly income comes from the review's DTI breakdown.
    grossIncomeAnnualEur: readAmount(data.grossIncomeEur),
    monthlyDebtsEur: readAmount(data.monthlyDebtsEur),
    monthlyTakeHomeEur: readAmount(data.monthlyTakeHomeEur),
    monthlyLivingCostsEur: readAmount(data.monthlyLivingCostsEur),
    termYears: readAmount(data.termYears),
    aprPct: readAmount(data.aprPct),
    dtiPct: readAmount(data.dtiPct),
    existingMortgageBalanceEur: readAmount(data.existingMortgageBalanceEur),
    estimatedValueEur: readAmount(data.estimatedValueEur),
    property: {
      addressLine1: readString(property.addressLine1),
      addressLine2: readString(property.addressLine2),
      eircode: readString(property.eircode),
      county: readString(property.county),
      propertyType: readString(property.propertyType),
      bedrooms: readAmount(property.bedrooms),
      floorAreaSqm: readAmount(property.floorAreaSqm),
      berRating: readString(property.berRating),
      askingPriceEur: readAmount(property.askingPriceEur),
    },
    createdAt: readDate(data.createdAt),
    submittedAt: readDate(data.submittedAt),
    decision: readDecision(data.decision),
    loanNote: readLoanNote(data.loanNote),
    auditTxHash: readNonEmptyString(data.auditTxHash),
  };
}

function readMonth(value: unknown) {
  const month = readString(value);

  return month !== null && /^\d{4}-(0[1-9]|1[0-2])$/.test(month) ? month : null;
}

// The stressed figures are stored flat in review/underwriting.dtiBreakdown (al-core SCHEMA.md),
// written by al-ai after each run. Nothing here is calculated in the browser; a missing field
// stays null and shows "Unavailable".
export function readStressTest(review: DocumentData): StressTest {
  const breakdown = readMap(review.dtiBreakdown);

  return {
    stressMarginPct: readAmount(breakdown.stressMarginPct),
    benchmarkRatePct: readAmount(breakdown.benchmarkRatePct),
    stressedRatePct: readAmount(breakdown.stressedRatePct),
    rateDate: readMonth(breakdown.rateDate),
    stressedRepaymentMonthlyEur: readAmount(breakdown.stressedRepaymentMonthlyEur),
    stressedDtiPct: readAmount(breakdown.stressedDtiPct),
    // A surplus can be negative: that is a shortfall, not an unusable value.
    surplusMonthlyEur: readNumber(breakdown.surplusMonthlyEur),
    stressedSurplusMonthlyEur: readNumber(breakdown.stressedSurplusMonthlyEur),
    dtiBand: readOneOf(breakdown.dtiBand, AFFORDABILITY_BANDS),
    surplusBand: readOneOf(breakdown.surplusBand, AFFORDABILITY_BANDS),
  };
}

function readValuationDetail(review: DocumentData): ValuationDetail {
  const detail = readMap(review.valuationDetail);
  const estimatedValueEur = readNumber(detail.estimatedValueEur);
  const displayAmount = readAmount(detail.displayEstimateEur);
  const displayEstimateEur = displayAmount !== null && Number.isInteger(displayAmount) ? displayAmount : null;
  const askingPriceGap = readNumber(detail.askingPriceGap);
  const priceNeedsReview = typeof detail.priceNeedsReview === 'boolean' ? detail.priceNeedsReview : null;
  const modelVersion = readString(detail.modelVersion)?.trim() || null;
  const supportWarnings: string[] = Array.isArray(detail.supportWarnings)
    ? detail.supportWarnings.filter((warning: unknown): warning is string => typeof warning === 'string' && warning.trim() !== '')
    : [];
  const breakdown = readValuationBreakdown(detail, estimatedValueEur);

  if (
    estimatedValueEur === null && displayEstimateEur === null && askingPriceGap === null &&
    priceNeedsReview === null && modelVersion === null &&
    breakdown.state === 'unavailable' && supportWarnings.length === 0
  ) {
    return { state: 'missing' };
  }

  return {
    state: 'available', estimatedValueEur, displayEstimateEur, askingPriceGap,
    priceNeedsReview, modelVersion, supportWarnings, breakdown,
  };
}

function readValuationBreakdown(
  detail: DocumentData,
  estimatedValueEur: number | null,
): Extract<ValuationDetail, { state: 'available' }>['breakdown'] {
  const baselineEur = readNumber(detail.baselineEur);
  const entries = detail.contributions;

  if (baselineEur === null || !Array.isArray(entries) || entries.length === 0) {
    return { state: 'unavailable' };
  }

  const contributions: { feature: string; value: string | number | null; eur: number }[] = [];

  for (const entry of entries) {
    const piece = readMap(entry);
    const feature = readString(piece.feature);
    // Effects can be negative. One unusable piece makes the whole breakdown unavailable.
    const eur = readNumber(piece.eur);
    if (feature === null || feature.trim() === '' || eur === null) {
      return { state: 'unavailable' };
    }
    const value = typeof piece.value === 'string' ? piece.value : readNumber(piece.value);
    contributions.push({ feature, value, eur });
  }

  const total = baselineEur + contributions.reduce((sum, { eur }) => sum + eur, 0);

  return {
    state: 'available',
    baselineEur,
    // Stable sorting keeps the stored order when two effects have the same magnitude.
    contributions: contributions.sort((a, b) => Math.abs(b.eur) - Math.abs(a.eur)),
    // Report a difference without changing any stored figure.
    discrepancyEur: estimatedValueEur === null ? null : estimatedValueEur - total,
  };
}

function readPolicyGate(value: unknown): PolicyGate | null {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    return null;
  }
  const gate = readMap(value);
  const strings = (list: unknown): string[] =>
    Array.isArray(list) ? list.filter((entry): entry is string => typeof entry === 'string') : [];

  return {
    effective: readOneOf(gate.effective, AI_RECOMMENDATIONS),
    original: readOneOf(gate.original, AI_RECOMMENDATIONS),
    conditions: strings(gate.conditions),
    breaches: strings(gate.breaches),
  };
}

export function toLoanFileReview(data: DocumentData): LoanFileReview {
  const breakdown = readMap(data.dtiBreakdown);

  return {
    state: 'available',
    riskTier: readOneOf(data.riskTier, RISK_TIERS),
    policyGate: readPolicyGate(data.policyGate),
    dtiBreakdown: {
      incomeMonthlyEur: readAmount(breakdown.incomeMonthlyEur),
      takeHomeMonthlyEur: readAmount(breakdown.takeHomeMonthlyEur),
      existingDebtsMonthlyEur: readAmount(breakdown.existingDebtsMonthlyEur),
      livingCostsMonthlyEur: readAmount(breakdown.livingCostsMonthlyEur),
      newRepaymentMonthlyEur: readAmount(breakdown.newRepaymentMonthlyEur),
      dtiPct: readAmount(breakdown.dtiPct),
    },
    stressTest: readStressTest(data),
    valuation: readValuationDetail(data),
  };
}

// The tier the loan file shows: a present stored tier wins, even an invalid one; only an absent
// stored tier uses the review's, the same precedence as the pipeline queue.
export function loanFileRiskTier(
  application: LoanFileApplication,
  review: LoanFileReview,
): StoredField<RiskTier> {
  if (application.riskTier != null) {
    return application.riskTier;
  }

  return review.state === 'available' ? review.riskTier : null;
}

// A route parameter that cannot be one Firestore document ID (empty, containing a slash, "." or
// "..", or a reserved __name__) is not looked up: it can only be "not found".
export function isDocumentId(value: string | undefined): value is string {
  return (
    typeof value === 'string' &&
    value !== '' &&
    value !== '.' &&
    value !== '..' &&
    !value.includes('/') &&
    !/^__.*__$/.test(value)
  );
}

// Metadata changes are listened for so that the server's answer is delivered even when it only
// confirms what the cache said.
const LISTEN_OPTIONS = { includeMetadataChanges: true } as const;

// With no backend reachable the SDK can raise a first snapshot from an empty cache. A missing
// document from the cache is not an answer: publishing it would say "not found" for an
// application that exists.
function isUnconfirmedMissing(snapshot: { exists(): boolean; metadata: { fromCache: boolean } }) {
  return snapshot.metadata.fromCache && !snapshot.exists();
}

function toLoanFileError(error: FirestoreError): LoanFileError {
  return error.code === 'permission-denied' ? 'forbidden' : 'unavailable';
}

export const firestoreLoanFileService: LoanFileService = {
  subscribeToLoanFile(applicationId, listener, onError) {
    if (!isDocumentId(applicationId)) {
      listener({ status: 'not-found' });
      return () => {};
    }

    // Undefined until the application's listener has answered; null when it does not exist.
    let application: LoanFileApplication | null | undefined;
    let review: LoanFileReview = { state: 'pending' };
    let stopped = false;
    const unsubscribers: Array<() => void> = [];

    const stop = () => {
      if (stopped) {
        return;
      }

      stopped = true;
      unsubscribers.forEach((unsubscribe) => unsubscribe());
    };

    // The file is published as soon as the application answers; the review never holds it back.
    const emit = () => {
      if (stopped || application === undefined) {
        return;
      }

      listener(application === null ? { status: 'not-found' } : { status: 'ready', application, review });
    };

    unsubscribers.push(
      onSnapshot(
        doc(db, 'applications', applicationId),
        LISTEN_OPTIONS,
        (snapshot) => {
          if (stopped || isUnconfirmedMissing(snapshot)) {
            return;
          }

          const data = snapshot.data();
          application = data ? toLoanFileApplication(snapshot.id, data) : null;
          emit();
        },
        (error) => {
          if (stopped) {
            return;
          }

          stop();
          onError(toLoanFileError(error));
        },
      ),
    );

    // A broker may read the review only when its copied brokerId is theirs (al-core/firestore.rules).
    unsubscribers.push(
      onSnapshot(
        doc(db, 'applications', applicationId, 'review', 'underwriting'),
        LISTEN_OPTIONS,
        (snapshot) => {
          if (stopped || isUnconfirmedMissing(snapshot)) {
            return;
          }

          const data = snapshot.data();
          review = data ? toLoanFileReview(data) : { state: 'absent' };
          emit();
        },
        () => {
          if (stopped) {
            return;
          }

          // The application stays readable without its review; the page says why figures are missing.
          review = { state: 'unavailable' };
          emit();
        },
      ),
    );

    return stop;
  },

  // A missing document, a refused read or a broken listener all read as "no log", so the page mints as it did before it.
  watchMintLog(applicationId, listener) {
    if (!isDocumentId(applicationId)) {
      listener(null);
      return () => {};
    }
    let stopped = false;
    const unsubscribe = onSnapshot(
      doc(db, 'applications', applicationId, 'audit', 'mintLog'),
      LISTEN_OPTIONS,
      (snapshot) => {
        if (stopped || snapshot.metadata.fromCache) return;
        const data = snapshot.data();
        listener(data ? toMintLog(data) : null);
      },
      () => { if (!stopped) listener(null); },
    );
    return () => {
      stopped = true;
      unsubscribe();
    };
  },
};
