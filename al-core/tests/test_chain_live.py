"""The audit registry client against a real contract (AL-172). Skipped unless CHAIN_LIVE_TEST=1 and a local Hardhat node is up:

    cd chain && npx hardhat node          (one terminal; it prints the test accounts and their keys)
    cd chain && npm run deploy:local      (another; writes chain/deployments/localhost.json)
    CHAIN_LIVE_TEST=1 CHAIN_REGISTRAR_PRIVATE_KEY=<account #0's key from the node> uv run pytest tests/test_chain_live.py
"""

import os
import uuid

import pytest

from app import audit, audit_store
from app.chain import AuditRegistry, ChainError
from tests.test_audit_record import FUNDED
from tests.test_audit_store import world  # noqa: F401  (a pytest fixture: app-funded's documents in a fake Firestore)

pytestmark = pytest.mark.skipif(os.getenv("CHAIN_LIVE_TEST") != "1", reason="needs a local Hardhat node, see the module docstring")


def test_a_hash_is_stored_once_read_back_and_never_replaced():
    registry = AuditRegistry.from_env()
    application_id = f"live-{uuid.uuid4()}"
    first = audit.audit_hash({"applicationId": application_id, "n": 1})
    second = audit.audit_hash({"applicationId": application_id, "n": 2})

    assert registry.record_of(application_id) is None
    stored = registry.store(application_id, first)
    assert stored.tx_hash and not stored.already_stored
    assert registry.record_of(application_id)[0] == first

    again = registry.store(application_id, first)
    assert again.already_stored and again.tx_hash is None
    with pytest.raises(ChainError, match="different audit hash"):
        registry.store(application_id, second)
    assert registry.record_of(application_id)[0] == first


def test_the_transaction_is_found_again_when_the_hash_was_stored_but_auditTxHash_never_saved(world):  # noqa: F811
    """The crash case: the hash reached the registry, the process stopped before auditTxHash was saved, and anchor runs again."""
    registry = AuditRegistry.from_env()
    stored = registry.store("app-funded", FUNDED["hash"])  # no auditTxHash is saved: this is the crash
    assert "auditTxHash" not in world.store["applications/app-funded"]

    done = audit_store.anchor("app-funded", registry)

    assert done.already_stored and done.tx_hash is None  # this call sent nothing
    saved = world.store["applications/app-funded"]["auditTxHash"]
    assert saved == registry.tx_of("app-funded")
    if stored.tx_hash:  # a fresh chain: it is the very transaction the write above returned
        assert saved == stored.tx_hash


def test_a_loan_note_is_minted_once_and_found_again_with_its_transaction():
    from app.loan_notes import LoanNotes, NoteTerms, borrower_ref

    notes = LoanNotes.from_env()
    application_id = f"live-{uuid.uuid4()}"
    terms = NoteTerms(27_000_000, 425, 360, "mortgage", borrower_ref("borrower1", "live-salt"))

    first = notes.mint(application_id, terms)
    assert first.token_id >= 1 and not first.already_minted
    assert first.contract_address == notes.address and first.tx_hash.startswith("0x")

    again = notes.mint(application_id, terms)
    assert again.already_minted and (again.token_id, again.tx_hash) == (first.token_id, first.tx_hash)

    other = NoteTerms(27_000_100, 425, 360, "mortgage", terms.borrower_ref)
    with pytest.raises(ChainError, match="different terms"):
        notes.mint(application_id, other)


def test_a_loan_note_is_closed_once_and_found_closed_again_with_its_transaction_and_time():
    from app.loan_notes import LoanNotes, NoteTerms, borrower_ref

    notes = LoanNotes.from_env()
    application_id = f"live-{uuid.uuid4()}"
    with pytest.raises(ChainError, match="no loan note on the chain"):
        notes.close(application_id)  # nothing minted yet, so nothing to close and nothing sent

    terms = NoteTerms(27_000_000, 425, 360, "mortgage", borrower_ref("borrower1", "live-salt"))
    minted = notes.mint(application_id, terms)

    first = notes.close(application_id)
    assert not first.already_closed and first.token_id == minted.token_id and first.tx_hash.startswith("0x")
    assert notes.contract.functions.noteOf(minted.token_id).call()[6] == 2  # Closed on the contract

    again = notes.close(application_id)
    assert again.already_closed and (again.token_id, again.tx_hash, again.closed_at) == (first.token_id, first.tx_hash, first.closed_at)
    assert first.closed_at.tzinfo is not None


def test_a_wallet_without_the_minter_role_cannot_close_a_note(monkeypatch):
    from app.loan_notes import LoanNotes, NoteTerms, borrower_ref

    stranger = os.getenv("CHAIN_LIVE_STRANGER_KEY")
    if not stranger:
        pytest.skip("set CHAIN_LIVE_STRANGER_KEY to a funded account that is not the minter")
    application_id = f"live-{uuid.uuid4()}"
    LoanNotes.from_env().mint(application_id, NoteTerms(1_000_000, 400, 120, "heloc", borrower_ref("borrower1", "live-salt")))
    outsider = LoanNotes.from_env({**os.environ, "CHAIN_MINTER_PRIVATE_KEY": stranger})
    with pytest.raises(ChainError, match="refused to close the loan note: .*AccessControlUnauthorizedAccount"):
        outsider.close(application_id)


def test_a_wallet_without_the_minter_role_is_refused_with_the_reason(monkeypatch):
    from app.loan_notes import LoanNotes, NoteTerms, borrower_ref

    stranger = os.getenv("CHAIN_LIVE_STRANGER_KEY")
    if not stranger:
        pytest.skip("set CHAIN_LIVE_STRANGER_KEY to a funded account that is not the minter")
    notes = LoanNotes.from_env({**os.environ, "CHAIN_MINTER_PRIVATE_KEY": stranger})
    terms = NoteTerms(1_000_000, 400, 120, "heloc", borrower_ref("borrower1", "live-salt"))
    with pytest.raises(ChainError, match="refused the loan note: .*AccessControlUnauthorizedAccount"):
        notes.mint(f"live-{uuid.uuid4()}", terms)


def test_the_audit_pack_reads_the_hash_back_from_the_chain():
    from app import audit_pack

    registry = AuditRegistry.from_env()
    application_id = f"live-{uuid.uuid4()}"
    stored_hash = audit.audit_hash({"applicationId": application_id, "n": 1})

    assert audit_pack._on_chain_hash(application_id) == (None, True)  # asked, and nothing is there
    registry.store(application_id, stored_hash)
    assert audit_pack._on_chain_hash(application_id) == (stored_hash, True)


def test_the_terms_of_a_note_match_what_the_contract_returns_for_its_token():
    from app.loan_notes import LOAN_TYPES, LoanNotes, NoteTerms, borrower_ref

    notes = LoanNotes.from_env()
    # EUR 60,000 over 15 years at 4.00%, as the mint works them out from loanAmountEur, termYears and aprPct
    terms = NoteTerms(6_000_000, 400, 180, "heloc", borrower_ref("borrower1", "live-salt"))
    minted = notes.mint(f"live-{uuid.uuid4()}", terms)

    on_chain = notes.contract.functions.noteOf(minted.token_id).call()
    assert (on_chain[2], on_chain[3], on_chain[4], on_chain[5]) == (6_000_000, 400, 180, LOAN_TYPES["heloc"])
    assert bytes(on_chain[1]).hex() == terms.borrower_ref
    assert minted.network == (os.getenv("CHAIN_NETWORK") or "localhost")


def test_both_transactions_decode_from_the_chain_as_they_were_sent():
    from app.chain import decode_transaction
    from app.loan_notes import LoanNotes, NoteTerms, borrower_ref

    registry, notes = AuditRegistry.from_env(), LoanNotes.from_env()
    application_id = f"live-{uuid.uuid4()}"
    audit_hash = audit.audit_hash({"applicationId": application_id, "n": 1})
    stored = registry.store(application_id, audit_hash)
    terms = NoteTerms(27_000_000, 425, 360, "mortgage", borrower_ref("borrower1", "live-salt"))
    minted = notes.mint(application_id, terms)
    ref = "0x" + audit.application_ref(application_id)

    store = decode_transaction(registry.w3, registry.contract, stored.tx_hash)
    assert store.function == "store(bytes32,bytes32)" and store.status == 1 and store.block_timestamp > 0
    assert {arg.name: arg.value for arg in store.args} == {"applicationRef": ref, "hash": "0x" + audit_hash}
    assert [event.name for event in store.events] == ["HashStored"]

    mint = decode_transaction(notes.w3, notes.contract, minted.tx_hash)
    assert {arg.name: arg.value for arg in mint.args} == {
        "applicationRef": ref, "borrowerRef": "0x" + terms.borrower_ref, "principalCents": 27_000_000, "aprBps": 425,
        "termMonths": 360, "loanType": 0,
    }
    assert [event.name for event in mint.events] == ["Transfer", "NoteMinted"]

    note = notes.read_note(application_id)
    assert (note.token_id, note.application_ref, note.principal_cents, note.status_name) == (minted.token_id, ref, 27_000_000, "active")
