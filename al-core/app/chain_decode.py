"""GET /core/applications/{id}/chain-decode reads a funded application's two transactions back from the chain and decodes them.

What went on the chain for a loan file, so an underwriter can see it in the chain's own terms:

- `audit_registry`: the AuditRegistry `store` transaction (the application's `auditTxHash`) decoded with the contract's ABI, its
  `HashStored` event, and what `recordOf` returns for the application now;
- `loan_note`: the LoanNote `mint` transaction (the loan note's `txHash`) decoded the same way, its `NoteMinted` and ERC-721
  `Transfer` events, and what `noteOf` returns for the application's token now;
- `references`: the application reference worked out here from the id (SHA-256), and the borrower reference worked out here from
  the borrower's uid and the server's salt, so they can be compared with the values on the chain;
- `record`, `agent_calls` and `verification`: the stored audit record and its check, exactly as the audit pack has them
  (app/audit_pack.py), so the hash the record gives can be compared with the hash read from the chain.

Everything under `audit_registry` and `loan_note` is read from the chain on each request, never from Firestore. Who may read it,
and the 404 and 409, are the audit pack's. 503 when this server has no chain settings, 502 when the chain can't be read.
"""

import os

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from web3.exceptions import Web3Exception

from app import audit, audit_pack
from app.audit_pack import AgentCallOut, VerificationOut
from app.auth import require_role
from app.chain import AuditRegistry, ChainError, DecodedTransaction, NotConfigured, decode_transaction
from app.loan_notes import LoanNotes, OnChainNote, borrower_ref

router = APIRouter(prefix="/core", tags=["chain decode"])


class ReferencesOut(BaseModel):
    application_ref: str  # SHA-256 of the application id, 0x-hex
    borrower_ref: str | None = None  # SHA-256 of the salt then the borrower's uid; null if this server has no salt


class RegistryOut(BaseModel):
    address: str
    hash: str | None = None  # what recordOf returns now, 0x-hex; null if the registry holds nothing for the application
    stored_at: int | None = None  # seconds since 1970
    transaction: DecodedTransaction | None = None  # null when the application has no auditTxHash


class LoanNoteChainOut(BaseModel):
    address: str
    note: OnChainNote | None = None  # what noteOf returns now; null if the contract has no note for the application
    transaction: DecodedTransaction


class ChainDecodeOut(BaseModel):
    application_id: str
    network: str  # CHAIN_NETWORK on this server, such as localhost or amoy
    chain_id: int  # read from the chain
    references: ReferencesOut
    audit_registry: RegistryOut
    loan_note: LoanNoteChainOut
    record: dict
    agent_calls: list[AgentCallOut]
    verification: VerificationOut


def _contracts() -> tuple[AuditRegistry, LoanNotes]:
    try:
        return AuditRegistry.from_env(), LoanNotes.from_env()
    except NotConfigured as exc:
        raise HTTPException(503, f"The blockchain is not set up on this server: {exc}")


@router.get("/applications/{application_id}/chain-decode", response_model=ChainDecodeOut)
def chain_decode(application_id: str, user: dict = Depends(require_role("underwriter", "broker"))):
    """The application's audit hash and loan note transactions, read from the chain and decoded, next to its audit record."""
    pack = audit_pack.build(application_id, user)
    note = pack["application"]["loan_note"]
    registry, notes = _contracts()
    salt = os.environ.get("BORROWER_REF_SALT", "")
    try:
        record = registry.record_of(application_id)
        audit_tx = pack["audit_tx_hash"]
        registry_out = {
            "address": registry.contract.address,
            "hash": "0x" + record[0] if record else None,
            "stored_at": record[1] if record else None,
            "transaction": decode_transaction(registry.w3, registry.contract, audit_tx) if audit_tx else None,
        }
        note_out = {
            "address": notes.address,
            "note": notes.read_note(application_id),
            "transaction": decode_transaction(notes.w3, notes.contract, note["tx_hash"]),
        }
        chain_id = notes.w3.eth.chain_id
    except ChainError as exc:
        raise HTTPException(502, str(exc))
    except (Web3Exception, OSError) as exc:  # chain_id, which is read outside the clients' own error handling
        raise HTTPException(502, f"the chain could not be read: {type(exc).__name__}")

    return {
        "application_id": pack["application_id"],
        "network": notes.network,
        "chain_id": chain_id,
        "references": {
            "application_ref": "0x" + audit.application_ref(application_id),
            "borrower_ref": "0x" + borrower_ref(pack["application"]["borrower_id"], salt) if salt else None,
        },
        "audit_registry": registry_out,
        "loan_note": note_out,
        "record": pack["record"],
        "agent_calls": pack["agent_calls"],
        "verification": pack["verification"],
    }
