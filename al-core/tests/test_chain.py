"""The audit registry client (AL-172), against stand-ins for web3 and the contract so CI needs no chain.
The real contract is checked by test_chain_live.py when a local Hardhat node is running."""

import json

import pytest
from web3 import Web3
from web3.exceptions import ContractLogicError, ExtraDataLengthError, Web3Exception
from web3.providers.base import BaseProvider

from app import audit, chain
from app.chain import AuditRegistry, ChainError, NotConfigured
from app.loan_notes import LoanNotes

HASH = audit.audit_hash({"applicationId": "app-funded"})
OTHER = audit.audit_hash({"applicationId": "app-funded", "x": 1})
KEY = "0x" + "11" * 32


class Call:
    revert = None  # set to make the next build_transaction fail the way a reverting contract does

    def __init__(self, fn):
        self.fn = fn

    def call(self):
        return self.fn()

    def build_transaction(self, params):
        if Call.revert:
            raise ContractLogicError(Call.revert)
        return {"to": "registry", **params, "args": self.fn}


class Functions:
    def __init__(self, registry):
        self.registry = registry

    def recordOf(self, ref):
        self.registry.refs_read.append(ref)
        return Call(self.registry.read)

    def store(self, ref, value):
        self.registry.stored_with.append((ref, value))
        return Call((ref, value))


class Events:
    """The registry's HashStored events: the transaction hashes to answer with, or an error to raise."""

    def __init__(self, registry):
        self.registry = registry

    def HashStored(self):
        return self

    def get_logs(self, from_block, argument_filters, to_block=None):
        self.registry.log_filters.append((from_block, to_block, argument_filters))
        if self.registry.log_error:
            raise self.registry.log_error
        return [{"transactionHash": bytes.fromhex(tx)} for tx in self.registry.log_txs]


class FakeContract:
    """Holds at most one record, like the registry for one application."""

    def __init__(self, record=None):
        self.record = record  # (bytes32 hash, stored_at) or None
        self.refs_read, self.stored_with = [], []
        self.log_txs, self.log_filters, self.log_error = [], [], None  # for tx_of
        self.functions = Functions(self)
        self.events = Events(self)

    def read(self):
        if self.record is None:
            raise ContractLogicError("UnknownApplication")
        return self.record


class FakeEth:
    block_number = 50  # a short local chain: one log query covers all of it

    def __init__(self, status=1, fail=None):
        self.status, self.fail, self.sent = status, fail, []

    def get_transaction_count(self, address, block="latest"):
        self.counted = block
        return 7

    def send_raw_transaction(self, raw):
        if self.fail:
            raise self.fail
        self.sent.append(raw)
        return bytes.fromhex("ab" * 32)

    def wait_for_transaction_receipt(self, tx_hash, timeout):
        return {"status": self.status}


class FakeAccount:
    address = "0xRegistrar"

    def sign_transaction(self, tx):
        class Signed:
            raw_transaction = b"signed"

        return Signed()


def registry(record=None, status=1, fail=None) -> AuditRegistry:
    reg = object.__new__(AuditRegistry)
    reg.account = FakeAccount()
    reg.contract = FakeContract(record)

    class W3:
        eth = FakeEth(status, fail)

    reg.w3 = W3()
    return reg


# ---- what is written ------------------------------------------------------------------------------------------------


def test_a_new_hash_is_signed_sent_and_its_transaction_hash_returned():
    reg = registry()
    stored = reg.store("app-funded", HASH)
    assert stored == chain.Stored(tx_hash="0x" + "ab" * 32, already_stored=False)
    assert reg.w3.eth.sent == [b"signed"]
    ref, value = reg.contract.stored_with[0]
    assert ref.hex() == audit.application_ref("app-funded") and value.hex() == HASH


def test_the_chain_gets_the_reference_not_the_application_id():
    reg = registry()
    reg.store("app-funded", HASH)
    assert b"app-funded" not in reg.contract.stored_with[0][0]


def test_the_same_hash_again_sends_nothing():
    reg = registry(record=(bytes.fromhex(HASH), 1793368451))
    assert reg.store("app-funded", HASH) == chain.Stored(tx_hash=None, already_stored=True)
    assert reg.w3.eth.sent == []


def steps_of(call):
    seen = []
    call(lambda step, text, tx_hash=None: seen.append((step, tx_hash)))
    return seen


def test_a_new_hash_reports_it_was_sent_with_its_transaction_and_then_confirmed():
    reg = registry()
    assert steps_of(lambda on_step: reg.store("app-funded", HASH, on_step)) == [
        ("audit_sent", "0x" + "ab" * 32), ("audit_confirmed", None),
    ]


def test_a_hash_already_stored_reports_that_and_nothing_sent():
    reg = registry(record=(bytes.fromhex(HASH), 1793368451))
    assert steps_of(lambda on_step: reg.store("app-funded", HASH, on_step)) == [("audit_already_anchored", None)]


def test_a_rejected_hash_reports_it_was_sent_but_never_confirmed():
    reg = registry(status=0)
    seen = []
    with pytest.raises(ChainError, match="rejected"):
        reg.store("app-funded", HASH, lambda step, text, tx_hash=None: seen.append(step))
    assert seen == ["audit_sent"]


def test_a_different_hash_for_an_application_that_has_one_is_an_error_and_sends_nothing():
    reg = registry(record=(bytes.fromhex(HASH), 1793368451))
    with pytest.raises(ChainError, match="different audit hash"):
        reg.store("app-funded", OTHER)
    assert reg.w3.eth.sent == []


def test_the_nonce_counts_pending_transactions_so_two_close_writes_do_not_collide():
    reg = registry()
    reg.store("app-funded", HASH)
    assert reg.w3.eth.counted == "pending"


def test_a_revert_keeps_its_reason_so_the_caller_can_tell_a_missing_role_from_a_second_write():
    Call.revert = "execution reverted: AccessControlUnauthorizedAccount"
    try:
        with pytest.raises(ChainError, match="refused the audit hash: .*AccessControlUnauthorizedAccount"):
            registry().store("app-funded", HASH)
    finally:
        Call.revert = None


def test_a_very_long_revert_reason_is_cut_short():
    Call.revert = "execution reverted: " + "x" * 1000
    try:
        with pytest.raises(ChainError) as e:
            registry().store("app-funded", HASH)
        assert len(str(e.value)) < 300
    finally:
        Call.revert = None


def test_a_rejected_transaction_is_an_error():
    with pytest.raises(ChainError, match="rejected"):
        registry(status=0).store("app-funded", HASH)


def test_a_chain_that_cannot_be_reached_is_an_error_that_does_not_leak_the_wire_details():
    with pytest.raises(ChainError, match="could not be stored") as e:
        registry(fail=Web3Exception("http://secret-node: boom")).store("app-funded", HASH)
    assert "secret-node" not in str(e.value)


@pytest.mark.parametrize("bad", ["", "xyz", "ab" * 31, "ab" * 33, "0x" + "zz" * 32])
def test_a_hash_that_is_not_32_bytes_of_hex_is_refused_before_anything_is_sent(bad):
    reg = registry()
    with pytest.raises(ChainError):
        reg.store("app-funded", bad)
    assert reg.w3.eth.sent == []


def test_a_hash_with_a_0x_prefix_is_accepted():
    assert registry().store("app-funded", "0x" + HASH).tx_hash


# ---- what is read ---------------------------------------------------------------------------------------------------


def test_record_of_is_none_when_nothing_is_stored_and_the_hash_and_time_when_it_is():
    assert registry().record_of("app-funded") is None
    assert registry(record=(bytes.fromhex(HASH), 5)).record_of("app-funded") == (HASH, 5)


def test_tx_of_reads_the_transaction_back_from_the_event_with_a_0x_prefix():
    reg = registry(record=(bytes.fromhex(HASH), 5))
    reg.contract.log_txs = ["ab" * 32]
    assert reg.tx_of("app-funded") == "0x" + "ab" * 32


def test_tx_of_asks_for_the_events_of_this_applications_reference_only():
    reg = registry()
    reg.tx_of("app-funded")
    assert reg.contract.log_filters == [(0, 50, {"applicationRef": bytes.fromhex(audit.application_ref("app-funded"))})]


def test_tx_of_is_none_when_the_registry_has_no_event_for_the_application():
    assert registry().tx_of("app-funded") is None


@pytest.mark.parametrize("error", [Web3Exception("down"), OSError("refused"), ContractLogicError("x")])
def test_tx_of_turns_a_chain_that_cannot_be_read_into_a_chain_error_without_the_wire_details(error):
    reg = registry()
    reg.contract.log_error = error
    with pytest.raises(ChainError, match="the chain could not be read") as caught:
        reg.tx_of("app-funded")
    assert "down" not in str(caught.value) and "refused" not in str(caught.value)


# ---- settings -------------------------------------------------------------------------------------------------------


def test_no_key_means_not_configured():
    with pytest.raises(NotConfigured, match="CHAIN_REGISTRAR_PRIVATE_KEY"):
        AuditRegistry.from_env({})


def test_no_address_and_no_deployment_file_means_not_configured(monkeypatch, tmp_path):
    monkeypatch.setattr(chain, "DEPLOYMENTS", tmp_path)
    with pytest.raises(NotConfigured, match="AUDIT_REGISTRY_ADDRESS"):
        AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY})


@pytest.mark.parametrize("setting,file", [({}, "localhost.json"), ({"CHAIN_NETWORK": ""}, "localhost.json"), ({"CHAIN_NETWORK": "amoy"}, "amoy.json")])
def test_the_deployment_file_is_named_after_the_chain_and_localhost_when_it_is_missing_or_empty(monkeypatch, tmp_path, setting, file):
    address = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"
    (tmp_path / file).write_text(json.dumps({"AuditRegistry": {"address": address}}))
    monkeypatch.setattr(chain, "DEPLOYMENTS", tmp_path)
    assert AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, **setting}).contract.address == address


@pytest.mark.parametrize("setting", [{}, {"CHAIN_NETWORK": ""}])
def test_an_empty_chain_name_does_not_look_for_a_file_called_dot_json(monkeypatch, tmp_path, setting):
    (tmp_path / ".json").write_text(json.dumps({"AuditRegistry": {"address": "0x" + "11" * 20}}))  # what an empty name used to find
    monkeypatch.setattr(chain, "DEPLOYMENTS", tmp_path)
    with pytest.raises(NotConfigured, match="localhost.json"):
        AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, **setting})


def test_the_registry_and_the_loan_note_client_look_for_the_same_file_with_the_default_env(monkeypatch, tmp_path):
    from app import loan_notes
    from app.loan_notes import LoanNotes

    deployed = {"AuditRegistry": {"address": "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"}, "LoanNote": {"address": "0x5FbDB2315678afecb367f032d93F642f64180aa3"}}
    (tmp_path / "localhost.json").write_text(json.dumps(deployed))
    monkeypatch.setattr(chain, "DEPLOYMENTS", tmp_path)
    monkeypatch.setattr(loan_notes, "DEPLOYMENTS", tmp_path)
    shipped = {"CHAIN_NETWORK": ""}  # what .env.example ships
    assert AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, **shipped}).contract.address == deployed["AuditRegistry"]["address"]
    assert LoanNotes.from_env({"CHAIN_MINTER_PRIVATE_KEY": KEY, **shipped}).address == deployed["LoanNote"]["address"]


def test_the_address_comes_from_the_setting_or_else_from_the_deployment_file(monkeypatch, tmp_path):
    address = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"
    assert AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, "AUDIT_REGISTRY_ADDRESS": address}).contract.address == address

    (tmp_path / "amoy.json").write_text(json.dumps({"AuditRegistry": {"address": address}}))
    monkeypatch.setattr(chain, "DEPLOYMENTS", tmp_path)
    assert AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, "CHAIN_NETWORK": "amoy"}).contract.address == address


def test_a_deployment_file_with_no_registry_address_is_not_configured(monkeypatch, tmp_path):
    (tmp_path / "localhost.json").write_text(json.dumps({"LoanNote": {"address": "0x1"}}))
    monkeypatch.setattr(chain, "DEPLOYMENTS", tmp_path)
    with pytest.raises(NotConfigured):
        AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY})


def test_the_registrar_account_is_the_one_the_key_makes():
    reg = AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, "AUDIT_REGISTRY_ADDRESS": "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"})
    assert reg.account.address.startswith("0x") and len(reg.account.address) == 42


# ---- Polygon's blocks ----------------------------------------------------------------------------

class _PolygonLikeNode(BaseProvider):
    """Answers every request with a Polygon-style block: 97 bytes of extraData, more than the 32 a standard block allows."""

    def make_request(self, method, params):
        block = {
            "number": "0x1", "hash": "0x" + "11" * 32, "parentHash": "0x" + "22" * 32, "timestamp": "0x1",
            "gasLimit": "0x1c9c380", "gasUsed": "0x0", "miner": "0x" + "00" * 20, "transactions": [],
            "extraData": "0x" + "ab" * 97,
        }
        return {"jsonrpc": "2.0", "id": 1, "result": block}

    def is_connected(self, show_traceback=False):
        return True


def test_a_plain_connection_refuses_a_polygon_block():
    # What al-core used to do: the first write to Polygon Amoy failed with ExtraDataLengthError before anything was sent.
    with pytest.raises(ExtraDataLengthError):
        Web3(_PolygonLikeNode()).eth.get_block("latest")


def test_the_registry_and_the_loan_notes_both_read_a_polygon_block():
    registry = AuditRegistry.from_env({"CHAIN_REGISTRAR_PRIVATE_KEY": KEY, "AUDIT_REGISTRY_ADDRESS": "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"})
    notes = LoanNotes.from_env({"CHAIN_MINTER_PRIVATE_KEY": KEY, "LOAN_NOTE_ADDRESS": "0x5FbDB2315678afecb367f032d93F642f64180aa3"})
    for w3 in (registry.w3, notes.w3):
        w3.provider = _PolygonLikeNode()
        assert w3.eth.get_block("latest")["number"] == 1
