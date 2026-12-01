"""GET /core/applications/{id}/chain-decode and the decoder behind it, against transactions built with the contracts' real ABIs.

The chain is a stand-in that answers get_transaction, get_transaction_receipt and get_block with what a node would, so the
call data and logs are decoded exactly as they would be from Hardhat or Amoy. test_chain_live.py runs it against a real node.
"""

import copy

import pytest
from eth_abi import encode
from hexbytes import HexBytes
from web3 import Web3
from web3.exceptions import TransactionNotFound

from app import audit, audit_pack, chain_decode
from app.chain import ABI as REGISTRY_ABI
from app.chain import AuditRegistry, ChainError, decode_transaction
from app.loan_notes import ABI as NOTE_ABI
from app.loan_notes import LoanNotes, OnChainNote, borrower_ref
from tests.test_applications import LATER, TOKEN, client, fake, sign_in  # noqa: F401
from tests.test_audit_record import FUNDED, funded_inputs

REGISTRY = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
NOTE = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"
SENDER = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
BANK = Web3.to_checksum_address("0x70997970c51812dc3a010c7d01b50e8d17dc79c8")  # Hardhat account 1
AUDIT_TX = "0x" + "ee" * 32
MINT_TX = "0x" + "ab" * 32
SALT = "test-salt"
REF = bytes.fromhex(audit.application_ref("app-funded"))
BORROWER = bytes.fromhex(borrower_ref("borrower1", SALT))
STORED_AT = 1_793_368_451
REAL_CONTRACTS = chain_decode._contracts


def topic(signature: str) -> bytes:
    return bytes(Web3.keccak(text=signature))


def log(address, topics, data, index):
    return {"address": address, "topics": [HexBytes(t) for t in topics], "data": HexBytes(data), "logIndex": index,
            "transactionIndex": 0, "transactionHash": HexBytes("00" * 32), "blockHash": HexBytes("cd" * 32), "blockNumber": 0}


class FakeEth:
    """A node that knows the given transactions: {hash: (tx, receipt)}; block n's time is STORED_AT + n."""

    chain_id = 31337

    def __init__(self, known):
        self.known, self.asked = known, []

    def get_transaction(self, tx_hash):
        self.asked.append(tx_hash)
        if tx_hash not in self.known:
            raise TransactionNotFound(f"Transaction with hash: '{tx_hash}' not found.")
        return self.known[tx_hash][0]

    def get_transaction_receipt(self, tx_hash):
        return self.known[tx_hash][1]

    def get_block(self, number):
        return {"number": number, "timestamp": STORED_AT + number}


def transaction(contract, function, args, block, logs):
    tx = {"to": contract.address, "from": SENDER, "input": HexBytes(contract.encode_abi(function, args=args))}
    receipt = {"transactionHash": HexBytes(tx_hash_of[function]), "blockNumber": block, "status": 1, "gasUsed": 51_000, "logs": logs}
    return tx, receipt


tx_hash_of = {"store": AUDIT_TX, "mint": MINT_TX}
registry_contract = Web3().eth.contract(address=REGISTRY, abi=REGISTRY_ABI)
note_contract = Web3().eth.contract(address=NOTE, abi=NOTE_ABI)
AUDIT_HASH = bytes.fromhex(FUNDED["hash"])


def store_tx(audit_hash=AUDIT_HASH):
    event = log(REGISTRY, [topic("HashStored(bytes32,bytes32,uint64)"), REF], encode(["bytes32", "uint64"], [audit_hash, STORED_AT + 4]), 0)
    return transaction(registry_contract, "store", [REF, audit_hash], 4, [event])


def mint_tx(extra_logs=()):
    transfer = log(NOTE, [topic("Transfer(address,address,uint256)"), bytes(12) + bytes(20), bytes(12) + bytes.fromhex(BANK[2:]), (7).to_bytes(32, "big")], b"", 0)
    minted = log(
        NOTE, [topic("NoteMinted(uint256,bytes32,bytes32,uint256,uint16,uint16,uint8)"), (7).to_bytes(32, "big"), REF],
        encode(["bytes32", "uint256", "uint16", "uint16", "uint8"], [BORROWER, 27_000_000, 425, 360, 0]), 1,
    )
    return transaction(note_contract, "mint", [REF, BORROWER, 27_000_000, 425, 360, 0], 5, [transfer, minted, *extra_logs])


def args_of(decoded):
    return {arg.name: arg.value for arg in decoded.args}


# ---- the decoder ---------------------------------------------------------------------------------------------------


def test_a_store_transaction_decodes_to_its_function_arguments_block_and_event():
    eth = FakeEth({AUDIT_TX: store_tx()})
    decoded = decode_transaction(type("W3", (), {"eth": eth})(), registry_contract, AUDIT_TX)

    assert decoded.function == "store(bytes32,bytes32)" and decoded.selector == decoded.input[:10]
    assert args_of(decoded) == {"applicationRef": "0x" + REF.hex(), "hash": "0x" + FUNDED["hash"]}
    assert [arg.raw for arg in decoded.args] == ["0x" + REF.hex(), "0x" + FUNDED["hash"]]  # the 32-byte words of the call data
    assert (decoded.block_number, decoded.block_timestamp, decoded.status) == (4, STORED_AT + 4, 1)
    assert decoded.contract_address == REGISTRY and decoded.from_address == SENDER and decoded.tx_hash == AUDIT_TX
    (event,) = decoded.events
    assert event.name == "HashStored" and args_of(event) == {
        "applicationRef": "0x" + REF.hex(), "hash": "0x" + FUNDED["hash"], "storedAt": STORED_AT + 4,
    }


def test_a_mint_transaction_decodes_its_terms_and_both_events_it_emitted():
    eth = FakeEth({MINT_TX: mint_tx()})
    decoded = decode_transaction(type("W3", (), {"eth": eth})(), note_contract, MINT_TX)

    assert decoded.function == "mint(bytes32,bytes32,uint256,uint16,uint16,uint8)"
    assert args_of(decoded) == {
        "applicationRef": "0x" + REF.hex(), "borrowerRef": "0x" + BORROWER.hex(), "principalCents": 27_000_000,
        "aprBps": 425, "termMonths": 360, "loanType": 0,
    }
    assert decoded.args[2].raw == "0x" + (27_000_000).to_bytes(32, "big").hex()
    transfer, minted = decoded.events
    assert transfer.name == "Transfer" and args_of(transfer) == {"from": "0x" + "00" * 20, "to": BANK, "tokenId": 7}
    assert minted.name == "NoteMinted" and args_of(minted)["tokenId"] == 7 and args_of(minted)["borrowerRef"] == "0x" + BORROWER.hex()


def test_a_log_from_another_contract_is_left_out_and_an_unknown_one_from_this_contract_is_kept_undecoded():
    other = log("0x" + "99" * 20, [topic("Whatever()")], b"", 2)
    unknown = log(NOTE, [topic("Whatever()")], b"\x01" * 32, 3)
    decoded = decode_transaction(type("W3", (), {"eth": FakeEth({MINT_TX: mint_tx([other, unknown])})})(), note_contract, MINT_TX)
    assert [event.name for event in decoded.events] == ["Transfer", "NoteMinted", None]
    assert decoded.events[2].args == [] and decoded.events[2].data == "0x" + "01" * 32


def test_a_transaction_the_chain_does_not_know_is_a_chain_error():
    with pytest.raises(ChainError, match="not on this chain"):
        decode_transaction(type("W3", (), {"eth": FakeEth({})})(), registry_contract, AUDIT_TX)


def test_a_transaction_sent_to_another_contract_is_a_chain_error():
    eth = FakeEth({MINT_TX: mint_tx()})
    with pytest.raises(ChainError, match="not sent to the contract"):
        decode_transaction(type("W3", (), {"eth": eth})(), registry_contract, MINT_TX)


# ---- the endpoint ---------------------------------------------------------------------------------------------------


def on_chain_note(**changes):
    note = OnChainNote(
        token_id=7, application_ref="0x" + REF.hex(), borrower_ref="0x" + BORROWER.hex(), principal_cents=27_000_000,
        apr_bps=425, term_months=360, loan_type=0, loan_type_name="mortgage", status=1, status_name="active",
        minted_at=STORED_AT + 5, closed_at=0,
    )
    return OnChainNote(**{**note.__dict__, **changes})


class Chain:
    """The two clients chain_decode uses, on one stand-in node, with what recordOf and noteOf answer."""

    def __init__(self, known, record=(FUNDED["hash"], STORED_AT + 4), note=None):
        w3 = type("W3", (), {"eth": FakeEth(known)})()
        self.eth = w3.eth
        self.registry = object.__new__(AuditRegistry)
        self.registry.w3, self.registry.contract = w3, registry_contract
        self.registry.record_of = lambda application_id: record
        self.notes = object.__new__(LoanNotes)
        self.notes.w3, self.notes.contract, self.notes.address, self.notes.network = w3, note_contract, NOTE, "localhost"
        self.notes.read_note = lambda application_id: note or on_chain_note()


@pytest.fixture
def world(fake, monkeypatch):
    """app-funded as the audit pack tests have it, with both of its transactions on the stand-in chain."""
    monkeypatch.setattr(audit_pack, "db", lambda: fake["db"])
    monkeypatch.setattr(audit_pack, "_registry", lambda: None)
    monkeypatch.setenv("BORROWER_REF_SALT", SALT)
    application, _run, calls = funded_inputs()
    store = fake["db"].store
    store["applications/app-funded"] = {
        **application, "borrowerId": "borrower1", "brokerId": "broker1", "status": "Funded", "auditTxHash": AUDIT_TX,
        "loanNote": {"tokenId": "7", "contractAddress": NOTE, "txHash": MINT_TX, "auditHash": FUNDED["hash"], "network": "localhost", "mintedAt": LATER},
    }
    store["applications/app-funded/audit/record"] = {**FUNDED["record"], "auditHash": FUNDED["hash"]}
    for call_id, doc in calls:
        store[f"ai_calls/{call_id}"] = doc
    chain = Chain({AUDIT_TX: store_tx(), MINT_TX: mint_tx()})
    monkeypatch.setattr(chain_decode, "_contracts", lambda: (chain.registry, chain.notes))
    sign_in(fake, "underwriter1", "underwriter")
    fake["chain"] = chain
    return fake


def decode(app_id="app-funded"):
    return client.get(f"/core/applications/{app_id}/chain-decode", headers=TOKEN)


def test_both_transactions_come_back_decoded_from_the_hashes_on_the_application(world):
    r = decode()
    assert r.status_code == 200
    body = r.json()
    assert world["chain"].eth.asked == [AUDIT_TX, MINT_TX]  # read from the chain by the hashes the application holds
    store, mint = body["audit_registry"]["transaction"], body["loan_note"]["transaction"]
    assert store["function"] == "store(bytes32,bytes32)" and store["block_number"] == 4 and store["events"][0]["name"] == "HashStored"
    assert mint["function"].startswith("mint(") and [e["name"] for e in mint["events"]] == ["Transfer", "NoteMinted"]
    assert body["audit_registry"]["address"] == REGISTRY and body["loan_note"]["address"] == NOTE
    assert (body["network"], body["chain_id"]) == ("localhost", 31337)


def test_the_references_worked_out_here_match_the_ones_on_the_chain(world):
    body = decode().json()
    mint_args = {arg["name"]: arg["value"] for arg in body["loan_note"]["transaction"]["args"]}
    assert body["references"]["application_ref"] == mint_args["applicationRef"] == body["loan_note"]["note"]["application_ref"]
    assert body["references"]["borrower_ref"] == mint_args["borrowerRef"]


def test_without_a_salt_the_borrower_reference_is_not_worked_out(world, monkeypatch):
    monkeypatch.delenv("BORROWER_REF_SALT")
    assert decode().json()["references"]["borrower_ref"] is None


def test_the_registry_and_the_note_are_read_live_next_to_the_record_and_its_check(world):
    body = decode().json()
    assert body["audit_registry"]["hash"] == "0x" + FUNDED["hash"] and body["audit_registry"]["stored_at"] == STORED_AT + 4
    assert body["loan_note"]["note"]["principal_cents"] == 27_000_000 and body["loan_note"]["note"]["loan_type_name"] == "mortgage"
    assert body["record"] == FUNDED["record"] and body["verification"]["computed_hash"] == FUNDED["hash"]
    assert [call["id"] for call in body["agent_calls"]] == [entry["id"] for entry in FUNDED["record"]["aiCalls"]]


def test_a_record_changed_after_it_was_hashed_no_longer_matches_the_hash_on_the_chain(world):
    world["db"].store["applications/app-funded/audit/record"]["creditMemo"] = "A different memo"
    body = decode().json()
    assert body["verification"]["verified"] is False
    assert "0x" + body["verification"]["computed_hash"] != body["audit_registry"]["hash"]


def test_an_application_without_an_audit_transaction_still_decodes_its_mint(world):
    del world["db"].store["applications/app-funded"]["auditTxHash"]
    body = decode().json()
    assert body["audit_registry"]["transaction"] is None and body["loan_note"]["transaction"]["function"].startswith("mint(")


def test_a_transaction_missing_from_the_chain_is_502(world, monkeypatch):
    chain = Chain({MINT_TX: mint_tx()})  # the audit transaction is not on this chain
    monkeypatch.setattr(chain_decode, "_contracts", lambda: (chain.registry, chain.notes))
    r = decode()
    assert r.status_code == 502 and "not on this chain" in r.json()["error"]["message"]


def test_a_server_without_chain_settings_is_503(world, monkeypatch):
    monkeypatch.setattr(chain_decode, "_contracts", REAL_CONTRACTS)
    monkeypatch.delenv("CHAIN_REGISTRAR_PRIVATE_KEY", raising=False)
    assert decode().status_code == 503


def test_the_assigned_broker_can_read_it(world):
    sign_in(world, "broker1", "broker")
    assert decode().status_code == 200


def test_another_brokers_application_is_404_and_a_borrower_is_403(world):
    sign_in(world, "broker2", "broker")
    assert decode().status_code == 404
    sign_in(world, "borrower1", "borrower")
    assert decode().status_code == 403


def test_it_needs_a_token():
    assert client.get("/core/applications/app-funded/chain-decode").status_code == 401


def test_before_the_loan_note_is_minted_it_is_409(world):
    store = world["db"].store
    store["applications/app-funded"].pop("loanNote")
    store["applications/app-funded"]["status"] = "Underwriter Approved"
    del store["applications/app-funded/audit/record"]
    assert decode().status_code == 409


def test_reading_it_changes_nothing(world):
    before = copy.deepcopy(world["db"].store)
    decode()
    assert world["db"].store == before
