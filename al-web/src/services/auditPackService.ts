import { doc, getDoc } from 'firebase/firestore';
import { ApiError, createApiClient, type ApiClient } from './apiClient';
import { readString } from './clientsService';
import { db } from './firebase';

// GET /core/applications/{id}/audit-pack (al-core app/audit_pack.py), with the API's snake_case names.
// The record is the canonical one the audit hash was worked out from, so it is kept exactly as returned.
export interface AuditPackVerification {
  computed_hash: string;
  stored_hash: string;
  loan_note_hash: string | null;
  on_chain_hash: string | null;
  on_chain_checked: boolean;
  calls_match: boolean;
  verified: boolean;
}

export interface AuditPackCall {
  id: string;
  agent: string | null;
  provider: string | null;
  model: string | null;
  output: string | null;
  created_at: string | null;
  sha256: string;
  matches: boolean;
}

export interface AuditPack {
  application_id: string;
  audit_hash: string;
  record: Record<string, unknown>;
  application: Record<string, unknown>;
  valuation: Record<string, unknown> | null;
  affordability: Record<string, unknown> | null;
  policy_gate: Record<string, unknown> | null;
  agent_calls: AuditPackCall[];
  audit_tx_hash: string | null;
  verification: AuditPackVerification;
}

// GET /core/applications/{id}/chain-decode (al-core app/chain_decode.py), cut to what the portal shows: the two transactions'
// hashes, the loan note as the contract holds it now, the fingerprint the registry holds, and the audit record with its check.
export interface OnChainNote {
  token_id: number;
  principal_cents: number;
  apr_bps: number;
  term_months: number;
  loan_type_name: string;
  minted_at: number; // seconds since 1970
}

export interface ChainDecode {
  application_id: string;
  network: string; // CHAIN_NETWORK on the server, such as localhost or amoy
  chain_id: number;
  audit_registry: { hash: string | null; stored_at: number | null; transaction: { tx_hash: string } | null };
  loan_note: { note: OnChainNote | null; transaction: { tx_hash: string } };
  record: Record<string, unknown>;
  agent_calls: AuditPackCall[];
  verification: AuditPackVerification;
}

export interface AuditPackService {
  getAuditPack(applicationId: string): Promise<AuditPack>;
  chainDecode(applicationId: string): Promise<ChainDecode>;
  // The fullName on users/{uid}, or null if it has none. Underwriters may read any profile; a broker is refused, so it rejects.
  userName(uid: string): Promise<string | null>;
}

function isMap(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function isAuditPack(value: unknown, applicationId: string): value is AuditPack {
  if (!isMap(value) || value.application_id !== applicationId || typeof value.audit_hash !== 'string') {
    return false;
  }
  const { verification } = value;

  return (
    isMap(value.record) &&
    isMap(value.application) &&
    Array.isArray(value.agent_calls) &&
    isMap(verification) &&
    typeof verification.verified === 'boolean' &&
    typeof verification.on_chain_checked === 'boolean' &&
    typeof verification.calls_match === 'boolean'
  );
}

function hasTxHash(value: unknown): value is { tx_hash: string } {
  return isMap(value) && typeof value.tx_hash === 'string';
}

function isNote(value: unknown): value is OnChainNote {
  return (
    isMap(value) &&
    ['token_id', 'principal_cents', 'apr_bps', 'term_months', 'minted_at'].every((key) => typeof value[key] === 'number') &&
    typeof value.loan_type_name === 'string'
  );
}

function isChainDecode(value: unknown, applicationId: string): value is ChainDecode {
  if (!isMap(value) || value.application_id !== applicationId) {
    return false;
  }
  const { audit_registry: registry, loan_note: note, verification } = value;

  return (
    typeof value.network === 'string' &&
    typeof value.chain_id === 'number' &&
    isMap(registry) &&
    (registry.hash === null || typeof registry.hash === 'string') &&
    (registry.stored_at === null || typeof registry.stored_at === 'number') &&
    (registry.transaction === null || hasTxHash(registry.transaction)) &&
    isMap(note) &&
    (note.note === null || isNote(note.note)) &&
    hasTxHash(note.transaction) &&
    isMap(value.record) &&
    Array.isArray(value.agent_calls) &&
    isMap(verification) &&
    typeof verification.computed_hash === 'string' &&
    typeof verification.verified === 'boolean' &&
    typeof verification.calls_match === 'boolean'
  );
}

export function createAuditPackService(client: ApiClient = createApiClient()): AuditPackService {
  return {
    async getAuditPack(applicationId) {
      const pack = await client.request<unknown>(
        `/core/applications/${encodeURIComponent(applicationId)}/audit-pack`,
        { method: 'GET' },
      );
      if (!isAuditPack(pack, applicationId)) {
        throw new ApiError('response', 'The server returned an unreadable audit pack. Reload and try again.');
      }
      return pack;
    },
    async chainDecode(applicationId) {
      const decoded = await client.request<unknown>(
        `/core/applications/${encodeURIComponent(applicationId)}/chain-decode`,
        { method: 'GET' },
      );
      if (!isChainDecode(decoded, applicationId)) {
        throw new ApiError('response', 'The server returned unreadable chain data. Reload and try again.');
      }
      return decoded;
    },
    async userName(uid) {
      const profile = await getDoc(doc(db, 'users', uid));
      return readString(profile.data()?.fullName);
    },
  };
}

export function auditPackFailureMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'Could not prepare the audit pack. Please try again.';
  }
  if (error.status === 409) {
    return 'The audit pack is available once the loan note is minted.';
  }
  if (error.status === 401) {
    return 'Your session has expired. Sign in again.';
  }
  if (error.status === 403 || error.status === 404) {
    return 'You are not allowed to download this audit pack.';
  }
  if (error.status === 503) {
    return "Couldn't reach the server. Try again.";
  }
  if (error.kind === 'network') {
    return 'Could not reach the server. Check your connection and try again.';
  }
  return error.message;
}

export function chainDecodeFailureMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'Could not read the chain. Please try again.';
  }
  if (error.status === 503) {
    // Matches the wording of al-core/app/chain_decode.py's 503 (both 503s share one error code); a 503 from the token
    // check (Firebase unreachable) is a plain outage. Change both together.
    return error.message.startsWith('The blockchain is not set up')
      ? 'The blockchain is not set up on this server, so there is nothing to decode.'
      : "Couldn't reach the server. Try again.";
  }
  if (error.status === 401) {
    return 'Your session has expired. Sign in again.';
  }
  if (error.status === 409) {
    return "The decision record for this loan note isn't stored yet, so there is nothing to check.";
  }
  if (error.status === 502) {
    // al-core's reason, such as "the chain could not be read: ConnectionError", as a sentence.
    return `${error.message.charAt(0).toUpperCase()}${error.message.slice(1)}.`;
  }
  if (error.kind === 'network') {
    return 'Could not reach the server. Check your connection and try again.';
  }
  return error.message;
}

export const apiAuditPackService = createAuditPackService();
