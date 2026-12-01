"""POST /core/applications/{id}/mint puts an approved loan on the chain as a loan note.

An underwriter calls it for an application that is Underwriter Approved. It anchors the decision's audit hash on the registry
(app/audit_store.py), mints the loan note (app/loan_notes.py), and then saves the note on the application and moves the status to
Funded in one guarded write, so the two can't disagree. If the chain fails, nothing is saved and the status stays Underwriter
Approved, so the underwriter can call it again. Calling it again is always safe: the registry and the contract each accept an
application once, and both hand back what is already there, so a mint that reached the chain but not Firestore is finished by
the retry and never repeated. A Funded application answers 200 with the note it has.

While an attempt runs, each real step it reaches (hash built, transaction sent, transaction confirmed, token id) is written to
applications/{id}/audit/mintLog, so the portal can show the mint's progress live. The log is a separate document because a
write to the application itself would change its update time and trip the guarded write at the end.
"""

import logging
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from google.cloud.firestore import SERVER_TIMESTAMP, ArrayUnion

from app import audit_store, loan_terms
from app import status as status_moves
from app.applications import ApplicationOut, _out, _update_if_unchanged
from app.audit import AuditRecordError, utc_iso
from app.auth import require_role
from app.chain import AuditRegistry, ChainError, NotConfigured, Step
from app.firestore import db
from app.loan_notes import LoanNotes, NoteTerms, borrower_ref
from app.loan_terms import LoanTermsError

router = APIRouter(prefix="/core", tags=["mint"])
log = logging.getLogger("al-core.mint")

MAX_TERM_MONTHS = 480  # the contract's limit
MAX_APR_BPS = 10_000


def audit_registry() -> AuditRegistry:
    try:
        return AuditRegistry.from_env()
    except NotConfigured as exc:
        raise HTTPException(503, f"The blockchain is not set up on this server: {exc}")


def loan_notes() -> LoanNotes:
    try:
        return LoanNotes.from_env()
    except NotConfigured as exc:
        raise HTTPException(503, f"The blockchain is not set up on this server: {exc}")


def _apr_pct(ref, doc: dict) -> float | None:
    """The rate on the note: the application's `aprPct`, which until pricing exists is the benchmark rate its DTI was worked out at."""
    if doc.get("aprPct") is not None:
        return doc["aprPct"]
    review = ref.collection("review").document("underwriting").get()
    breakdown = (review.to_dict() or {}).get("dtiBreakdown") if review.exists else None
    return (breakdown or {}).get("benchmarkRatePct")


def _terms(ref, doc: dict) -> NoteTerms:
    """The note's terms from the stored application, or a 409 saying what is missing (the chain is not touched).

    The type, amount and term come from app/loan_terms.py, the same functions the audit record uses.
    """
    try:
        kind, cents, term_months = loan_terms.loan_type(doc), loan_terms.principal_cents(doc), loan_terms.term_months(doc)
    except LoanTermsError as exc:
        raise HTTPException(409, f"{exc}, so a loan note can't be minted")
    apr = _apr_pct(ref, doc)
    if apr is None:
        raise HTTPException(409, "The application has no rate yet (aprPct or the DTI breakdown's benchmark rate), so a loan note can't be minted")
    apr_bps = loan_terms.scaled(apr)
    if term_months > MAX_TERM_MONTHS:
        raise HTTPException(409, f"A loan note can't have a term over {MAX_TERM_MONTHS // 12} years")
    if not 0 <= apr_bps <= MAX_APR_BPS:
        raise HTTPException(409, "A loan note's rate must be between 0% and 100%")
    try:
        borrower = borrower_ref(doc["borrowerId"], os.environ.get("BORROWER_REF_SALT", ""))
    except NotConfigured as exc:
        raise HTTPException(503, f"The blockchain is not set up on this server: {exc}")
    return NoteTerms(principal_cents=cents, apr_bps=apr_bps, term_months=term_months, loan_type=kind, borrower_ref=borrower)


def _line(step: str, text: str, tx_hash: str | None = None) -> dict:
    line = {"at": utc_iso(datetime.now(timezone.utc)), "step": step, "text": text}
    if tx_hash:
        line["txHash"] = tx_hash
    return line


class MintLog:
    """applications/{id}/audit/mintLog: one mint attempt's progress, in SCHEMA.md's shape. Only something to watch, so a
    write that fails is logged and the mint carries on."""

    def __init__(self, doc):
        self.doc = doc

    def _write(self, write, data: dict) -> None:
        try:
            write(data)
        except Exception as exc:
            log.warning("mintLog write failed for %s: %s", self.doc.path, exc)

    def start(self) -> None:
        self._write(self.doc.set, {"status": "running", "startedAt": SERVER_TIMESTAMP, "lines": [_line("started", "Mint started")]})

    def step(self, step: str, text: str, tx_hash: str | None = None) -> None:
        self._write(self.doc.update, {"lines": ArrayUnion([_line(step, text, tx_hash)])})

    def done(self) -> None:
        self._write(self.doc.update, {"status": "done", "lines": ArrayUnion([_line("funded", "The application is Funded")])})

    def failed(self, error: str) -> None:
        self._write(self.doc.update, {"status": "failed", "error": error, "lines": ArrayUnion([_line("failed", error)])})


@router.post("/applications/{application_id}/mint", response_model=ApplicationOut, status_code=201)
def mint_loan_note(application_id: str, response: Response, user: dict = Depends(require_role("underwriter"))):
    """Mint the loan note for an Underwriter Approved application and move it to Funded.

    201 with the application and its `loan_note` the first time; 200 with the same note if it is already Funded. Any other
    status is 409, as is an application that is missing its amount, term or rate, or has no complete AI run to hash. A chain that
    is down or refuses is 502 and the application stays Underwriter Approved. A server without chain settings is 503.
    """
    ref = db().collection("applications").document(application_id)
    snap = ref.get()
    if not snap.exists:
        raise HTTPException(404, "No application with that id")
    doc = snap.to_dict()
    if doc.get("status") == "Funded" and doc.get("loanNote"):
        response.status_code = 200
        return _out(ref.id, doc)
    if doc.get("status") != "Underwriter Approved":
        raise HTTPException(409, f"Only an application that is Underwriter Approved can be minted; this one is {doc.get('status')}")

    mint_log = MintLog(ref.collection("audit").document("mintLog"))
    mint_log.start()
    try:
        out = _mint(ref, doc, user["uid"], response, mint_log.step)
    except HTTPException as exc:
        mint_log.failed(str(exc.detail))
        raise
    except Exception:
        mint_log.failed("The mint stopped on an unexpected error")
        raise
    mint_log.done()
    return out


def _mint(ref, doc: dict, uid: str, response: Response, step: Step) -> ApplicationOut:
    application_id = ref.id
    terms = _terms(ref, doc)
    registry, notes = audit_registry(), loan_notes()
    try:
        anchored = audit_store.anchor(application_id, registry, step)
        minted = notes.mint(application_id, terms, step)
    except AuditRecordError as exc:
        raise HTTPException(409, str(exc))
    except ChainError as exc:
        raise HTTPException(502, str(exc))

    # The anchor wrote auditTxHash to the application, so read it again for the guarded write, and see whether a
    # concurrent call has already finished the job.
    snap = ref.get()
    doc, read_at = snap.to_dict(), snap.update_time
    if doc.get("status") == "Funded" and doc.get("loanNote"):
        response.status_code = 200
        return _out(ref.id, doc)
    note = {
        "tokenId": str(minted.token_id), "contractAddress": minted.contract_address, "txHash": minted.tx_hash,
        "auditHash": anchored.audit_hash, "network": minted.network, "mintedAt": SERVER_TIMESTAMP,
    }
    extra = {"loanNote": note}
    if doc.get("aprPct") is None:
        # The rate came from the DTI breakdown, which a borrower can't read. Saving what went on the chain as aprPct, in the
        # same write as the note, means the application always shows the rate its loan note holds.
        extra["aprPct"] = terms.apr_bps / 100
    changes = status_moves.plan_move(doc, "Funded", status_moves.MINT, uid, extra=extra)
    _update_if_unchanged(ref, changes, read_at)
    return _out(ref.id, ref.get().to_dict())
