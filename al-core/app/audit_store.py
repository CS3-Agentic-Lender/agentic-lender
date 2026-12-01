"""Anchor a signed-off application's decision: build its audit record, save it, put its hash on the registry, keep the transaction.

`anchor` is what the mint step calls once the underwriter has signed off (the loan note also stores this hash):

1. read the application and its latest complete AI run with every logged call (the documents the underwriter judged);
2. build the audit record and hash it (app/audit.py, the one shared function);
3. save the record with its `auditHash` at applications/{id}/audit/record, never replacing a record with another hash;
4. write the hash to the registry (app/chain.py), which accepts it once;
5. keep the transaction hash on the application as `auditTxHash`.

It is safe to call again: the same record gives the same hash, the registry answers "already stored", and nothing is rewritten.
The order matters. The record is saved before the chain write, so a crash in between leaves a record that a retry anchors. A
crash after the chain write but before `auditTxHash` was saved leaves the hash on the registry and the pointer empty: the retry
finds the hash stored, reads the transaction back from the registry's `HashStored` event and saves it. An application that
already has an `auditTxHash` is never changed, and if the event can't be found or read the anchor still succeeds, with the
pointer left empty and the reason logged.
"""

import logging
from dataclasses import dataclass

from google.cloud.firestore import SERVER_TIMESTAMP
from google.cloud.firestore_v1.base_query import FieldFilter

from app import audit
from app.audit import AuditRecordError
from app.chain import AuditRegistry, ChainError, Step, no_step
from app.firestore import db

log = logging.getLogger("al-core.audit_store")


@dataclass(frozen=True)
class Anchored:
    record: dict
    audit_hash: str
    tx_hash: str | None  # the transaction sent now; None when the registry already held this hash (even if it was then read back)
    already_stored: bool


def _latest_complete_run(application_id: str) -> tuple[str, dict]:
    runs = [
        (snap.id, snap.to_dict())
        for snap in db().collection("ai_runs").where(filter=FieldFilter("applicationId", "==", application_id)).stream()
    ]
    complete = [(run_id, run) for run_id, run in runs if run.get("status") == "complete"]
    if not complete:
        raise AuditRecordError("the application has no complete AI run")
    return max(complete, key=lambda item: (audit.plain(item[1].get("startedAt")) or "", item[0]))


def _keep_the_transaction_found_on_the_registry(ref, application_id: str, registry: AuditRegistry) -> None:
    """The hash was already on the registry but the application has no transaction for it: read it back and save it."""
    try:
        tx_hash = registry.tx_of(application_id)
    except ChainError as exc:
        log.warning("auditTxHash left empty for %s: %s", application_id, exc)
        return
    if tx_hash is None:
        log.warning("auditTxHash left empty for %s: the registry has the hash but no event for it was found", application_id)
        return
    ref.update({"auditTxHash": tx_hash, "updatedAt": SERVER_TIMESTAMP})


def anchor(application_id: str, registry: AuditRegistry, on_step: Step = no_step) -> Anchored:
    ref = db().collection("applications").document(application_id)
    snap = ref.get()
    if not snap.exists:
        raise AuditRecordError("No application with that id")
    application = snap.to_dict()

    run_id, run = _latest_complete_run(application_id)
    calls = [
        (call.id, call.to_dict())
        for call in db().collection("ai_calls").where(filter=FieldFilter("runId", "==", run_id)).stream()
    ]
    record = audit.build_record(application_id, application, run, calls)
    audit_hash = audit.audit_hash(record)
    on_step("audit_hashed", f"Audit record built and hashed: {audit_hash[:12]}")

    saved = ref.collection("audit").document("record")
    existing = saved.get()
    if existing.exists:
        if existing.to_dict().get("auditHash") != audit_hash:
            raise AuditRecordError("an audit record with a different hash is already saved for this application")
    else:
        saved.set({**record, "auditHash": audit_hash})

    stored = registry.store(application_id, audit_hash, on_step)
    if stored.tx_hash:
        ref.update({"auditTxHash": stored.tx_hash, "updatedAt": SERVER_TIMESTAMP})
    elif not application.get("auditTxHash"):
        _keep_the_transaction_found_on_the_registry(ref, application_id, registry)
    return Anchored(record, audit_hash, stored.tx_hash, stored.already_stored)
