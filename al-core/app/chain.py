"""The audit registry on the chain: write an application's audit hash once, and read it back.

Only a SHA-256 reference of the application id and the SHA-256 audit hash go on-chain (app/audit.py), so no personal data does.
The registry accepts one hash per application and refuses a second, so calling `store` again with the same hash is safe (it
returns the hash that is already there) and with a different hash is an error. The signing wallet is a server-held testnet
key read from the environment, never from a file in the repo. Settings (names are in .env.example):

    CHAIN_RPC_URL                  default http://127.0.0.1:8545 (the local Hardhat node)
    CHAIN_REGISTRAR_PRIVATE_KEY    the registrar wallet's key, a testnet wallet only
    AUDIT_REGISTRY_ADDRESS         the deployed AuditRegistry; if unset, chain/deployments/<CHAIN_NETWORK>.json is used
    CHAIN_NETWORK                  default localhost; an empty value, as .env.example has, means the default too
    CHAIN_START_BLOCK              the block the contracts were deployed in, where looking up a past event stops; if unset,
                                   the deployment file's deployBlock, else 0
"""

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from web3 import Web3
from web3.exceptions import ContractLogicError, TransactionNotFound, Web3Exception
from web3.middleware import ExtraDataToPOAMiddleware

from app.audit import application_ref

DEPLOYMENTS = Path(__file__).resolve().parent.parent / "chain" / "deployments"
DEFAULT_RPC_URL = "http://127.0.0.1:8545"
RECEIPT_TIMEOUT_S = 60

# Told about each real point a chain write reaches (sent, confirmed, already there), so the mint can show its progress
# (app/mint.py writes them to applications/{id}/audit/mintLog). Called as step(name, text, tx_hash=None).
Step = Callable[..., None]


def no_step(step: str, text: str, tx_hash: str | None = None) -> None:
    pass


def connect(rpc_url: str) -> Web3:
    """A connection to the chain at rpc_url, for the audit registry and the loan notes alike.

    Polygon's blocks carry more than 32 bytes of extraData, which web3.py refuses (ExtraDataLengthError) unless this
    middleware moves it aside, so without it every write to Polygon Amoy fails before it is sent. It changes nothing on a
    chain whose blocks are standard, such as the local Hardhat node.
    """
    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 15}))
    w3.middleware_onion.inject(ExtraDataToPOAMiddleware, name="extradata_to_poa", layer=0)
    return w3


# A public RPC caps how many blocks one log query may span: PublicNode, Polygon Amoy's free one, refuses more than 10,000.
# Amoy makes about 43,000 blocks a day, so a query from block 0, or even from the deploy block a day later, is refused.
MAX_LOG_BLOCKS = 10_000


def start_block(env: dict, network: str) -> int:
    """Where looking up a past event stops: CHAIN_START_BLOCK, else the deployment file's deployBlock, else 0 (a local chain)."""
    value = (env.get("CHAIN_START_BLOCK") or "").strip()
    if value:
        if not value.isdigit():
            raise NotConfigured("CHAIN_START_BLOCK must be a block number (a whole number, 0 or more)")
        return int(value)
    try:
        return int(json.loads((DEPLOYMENTS / f"{network}.json").read_text()).get("deployBlock", 0))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0


def find_logs(w3: Web3, event, argument_filters: dict, start: int = 0) -> list:
    """The event's logs that match, searched newest first in windows of at most MAX_LOG_BLOCKS blocks, down to `start`.

    It stops at the first window with a match, which is almost always the newest: these lookups recover a mint, close or
    audit write that has only just happened. Nothing found anywhere from `start` to the latest block is an empty list. A chain
    that cannot be read raises, as before, for the caller to turn into a ChainError.
    """
    to_block = w3.eth.block_number
    while to_block >= start:
        from_block = max(start, to_block - MAX_LOG_BLOCKS + 1)
        found = event.get_logs(from_block=from_block, to_block=to_block, argument_filters=argument_filters)
        if found:
            return list(found)
        to_block = from_block - 1
    return []

# Only what al-core uses: two functions and the event that carries a write's transaction.
ABI = [
    {
        "type": "event", "name": "HashStored", "anonymous": False,
        "inputs": [
            {"name": "applicationRef", "type": "bytes32", "indexed": True},
            {"name": "hash", "type": "bytes32", "indexed": False},
            {"name": "storedAt", "type": "uint64", "indexed": False},
        ],
    },
    {
        "type": "function", "name": "store", "stateMutability": "nonpayable", "outputs": [],
        "inputs": [{"name": "applicationRef", "type": "bytes32"}, {"name": "hash", "type": "bytes32"}],
    },
    {
        "type": "function", "name": "recordOf", "stateMutability": "view",
        "inputs": [{"name": "applicationRef", "type": "bytes32"}],
        "outputs": [{"name": "hash", "type": "bytes32"}, {"name": "storedAt", "type": "uint64"}],
    },
]


class ChainError(Exception):
    """The chain could not be reached or refused the write."""


class NotConfigured(ChainError):
    """A setting the registry needs is missing."""


# ---- reading a transaction back: what was called, with what, and what it emitted --------------------------------------


@dataclass(frozen=True)
class DecodedValue:
    name: str
    type: str  # the Solidity type, such as bytes32 or uint16
    value: str | int  # bytes as 0x-hex, numbers as numbers, addresses checksummed
    raw: str  # the 32-byte word it was read from: the call data's argument slot, an event topic or a data word


@dataclass(frozen=True)
class DecodedEvent:
    name: str | None  # None for a log this contract's ABI here does not describe
    address: str
    log_index: int
    args: list[DecodedValue]
    topics: list[str]
    data: str


@dataclass(frozen=True)
class DecodedTransaction:
    tx_hash: str
    contract_address: str  # the `to` of the transaction, which is the contract it called
    from_address: str
    function: str  # its signature, such as store(bytes32,bytes32)
    selector: str  # the first four bytes of the input, which name the function
    args: list[DecodedValue]
    input: str  # the whole call data, as sent
    block_number: int
    block_timestamp: int  # seconds since 1970, the block's own time
    status: int  # 1 when it succeeded
    gas_used: int
    events: list[DecodedEvent]


def _hex(value) -> str:
    return "0x" + bytes(value).hex()


def _plain(value):
    return _hex(value) if isinstance(value, (bytes, bytearray)) else value


def _words(blob: bytes) -> list[str]:
    return [_hex(blob[i:i + 32]) for i in range(0, len(blob), 32)]


def _decode_log(contract, log) -> DecodedEvent:
    topics = [_hex(topic) for topic in log["topics"]]
    data = bytes(log["data"])
    known = {getattr(contract.events, item["name"])().topic: item for item in contract.abi if item["type"] == "event"}
    item = known.get(topics[0]) if topics else None
    args = []
    if item is not None:
        decoded = getattr(contract.events, item["name"])().process_log(log)["args"]
        indexed, words = iter(topics[1:]), iter(_words(data))  # every argument here is a static type: one word each
        for field in item["inputs"]:
            raw = next(indexed) if field["indexed"] else next(words)
            args.append(DecodedValue(field["name"], field["type"], _plain(decoded[field["name"]]), raw))
    return DecodedEvent(item["name"] if item else None, log["address"], log["logIndex"], args, topics, _hex(data))


def decode_transaction(w3: Web3, contract, tx_hash: str) -> DecodedTransaction:
    """A transaction sent to `contract`, read from the chain and decoded with its ABI: the call, its arguments, its block and
    the events the contract emitted. Nothing comes from Firestore. A hash this chain does not know, or a transaction sent to
    another address, is a ChainError."""
    try:
        tx = w3.eth.get_transaction(tx_hash)
        receipt = w3.eth.get_transaction_receipt(tx_hash)
        block = w3.eth.get_block(receipt["blockNumber"])
    except TransactionNotFound:
        raise ChainError(f"the transaction {tx_hash} is not on this chain") from None
    except (Web3Exception, OSError) as exc:
        raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None
    if Web3.to_checksum_address(tx["to"] or "0x" + "00" * 20) != contract.address:
        raise ChainError(f"the transaction {tx_hash} was not sent to the contract at {contract.address}")
    data = bytes(tx["input"])
    try:
        function, decoded = contract.decode_function_input(data)
    except (ValueError, Web3Exception):
        raise ChainError(f"the transaction {tx_hash} calls a function this ABI does not describe") from None
    words = _words(data[4:])  # every argument here is a static type, so argument i is word i
    args = [
        DecodedValue(field["name"], field["type"], _plain(decoded[field["name"]]), words[i])
        for i, field in enumerate(function.abi["inputs"])
    ]
    events = [_decode_log(contract, log) for log in receipt["logs"] if log["address"] == contract.address]
    return DecodedTransaction(
        tx_hash=_hex(receipt["transactionHash"]), contract_address=contract.address, from_address=tx["from"],
        function=function.abi_element_identifier, selector=_hex(data[:4]), args=args, input=_hex(data),
        block_number=receipt["blockNumber"], block_timestamp=block["timestamp"], status=receipt["status"],
        gas_used=receipt["gasUsed"], events=events,
    )


@dataclass(frozen=True)
class Stored:
    tx_hash: str | None  # None when the same hash was already stored, so nothing was sent
    already_stored: bool


def _bytes32(hex_text: str) -> bytes:
    try:
        raw = bytes.fromhex(hex_text.removeprefix("0x"))
    except ValueError:
        raise ChainError("a hash must be hexadecimal") from None
    if len(raw) != 32:
        raise ChainError("a hash must be 32 bytes (64 hex characters)")
    return raw


class AuditRegistry:
    start_block = 0  # where tx_of stops looking back

    def __init__(self, w3: Web3, address: str, private_key: str, start_block: int = 0):
        self.w3 = w3
        self.account = w3.eth.account.from_key(private_key)
        self.contract = w3.eth.contract(address=Web3.to_checksum_address(address), abi=ABI)
        self.start_block = start_block

    @classmethod
    def from_env(cls, env: dict | None = None) -> "AuditRegistry":
        env = os.environ if env is None else env
        key = env.get("CHAIN_REGISTRAR_PRIVATE_KEY", "")
        if not key:
            raise NotConfigured("CHAIN_REGISTRAR_PRIVATE_KEY is not set")
        network = env.get("CHAIN_NETWORK") or "localhost"  # an empty value would look for a file called .json
        address = env.get("AUDIT_REGISTRY_ADDRESS", "")
        if not address:
            path = DEPLOYMENTS / f"{network}.json"
            try:
                address = json.loads(path.read_text())["AuditRegistry"]["address"]
            except (OSError, KeyError, ValueError):
                raise NotConfigured(f"AUDIT_REGISTRY_ADDRESS is not set and {path.name} has no AuditRegistry address") from None
        return cls(connect(env.get("CHAIN_RPC_URL", DEFAULT_RPC_URL)), address, key, start_block(env, network))

    def record_of(self, application_id: str) -> tuple[str, int] | None:
        """The stored (audit hash, stored-at time) for an application, or None if nothing is stored."""
        ref = bytes.fromhex(application_ref(application_id))
        try:
            stored_hash, stored_at = self.contract.functions.recordOf(ref).call()
        except ContractLogicError:
            return None  # UnknownApplication
        except (Web3Exception, OSError) as exc:
            raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None
        return stored_hash.hex(), stored_at

    def tx_of(self, application_id: str) -> str | None:
        """The transaction that stored this application's hash, read back from the registry's event, or None if there is none."""
        ref = bytes.fromhex(application_ref(application_id))
        try:
            events = find_logs(self.w3, self.contract.events.HashStored(), {"applicationRef": ref}, self.start_block)
        except (ContractLogicError, Web3Exception, OSError) as exc:
            raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None
        if not events:
            return None
        return "0x" + events[0]["transactionHash"].hex().removeprefix("0x")

    def store(self, application_id: str, audit_hash: str, on_step: Step = no_step) -> Stored:
        """Write the audit hash for an application. The same hash again is safe; a different one is an error."""
        value = _bytes32(audit_hash)
        existing = self.record_of(application_id)
        if existing is not None:
            if existing[0] == value.hex():
                on_step("audit_already_anchored", "The audit hash is already on the registry")
                return Stored(tx_hash=None, already_stored=True)
            raise ChainError("a different audit hash is already stored for this application")

        ref = bytes.fromhex(application_ref(application_id))
        try:
            tx = self.contract.functions.store(ref, value).build_transaction(
                # "pending" counts transactions still waiting to be mined, so two writes close together get different nonces
                {"from": self.account.address, "nonce": self.w3.eth.get_transaction_count(self.account.address, "pending")}
            )
            signed = self.account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
            sent = "0x" + tx_hash.hex().removeprefix("0x")
            on_step("audit_sent", "Audit hash sent to the registry", sent)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=RECEIPT_TIMEOUT_S)
        except ContractLogicError as exc:  # the contract said no, and the reason helps: a missing role, a hash already stored
            reason = str(getattr(exc, "message", None) or exc)[:200]
            raise ChainError(f"the chain refused the audit hash: {reason}") from None
        except (Web3Exception, OSError) as exc:
            raise ChainError(f"the audit hash could not be stored: {type(exc).__name__}") from None
        if receipt["status"] != 1:
            raise ChainError("the chain rejected the audit hash")
        on_step("audit_confirmed", "Audit hash confirmed on the chain")
        return Stored(tx_hash=sent, already_stored=False)
