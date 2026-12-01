"""The loan note contract on the chain: mint an application's note once and close it once, and find either again if the call was cut short.

The note holds the loan's principal (euro cents), APR (basis points), term (months) and type, plus two references that carry no
personal data: the SHA-256 of the application id (app/audit.py, the same one the audit registry uses) and a salted SHA-256 of the
borrower's uid. The contract refuses a second note for the same application, so `mint` first looks for one and hands it back
if it exists: a mint that reached the chain but never reached Firestore is picked up by the retry, never repeated.
The signing wallet is a server-held testnet key from the environment. Settings (names are in .env.example):

    CHAIN_RPC_URL               default http://127.0.0.1:8545 (the local Hardhat node)
    CHAIN_MINTER_PRIVATE_KEY    the wallet holding the contract's MINTER_ROLE, a testnet wallet only
    LOAN_NOTE_ADDRESS           the deployed LoanNote; if unset, chain/deployments/<CHAIN_NETWORK>.json is used
    CHAIN_NETWORK               default localhost
    CHAIN_START_BLOCK           where looking up a past mint or close stops (see app/chain.py)
    BORROWER_REF_SALT           the secret mixed into the borrower reference; it never leaves al-core
"""

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone

from web3 import Web3
from web3.exceptions import ContractLogicError, Web3Exception
from web3.logs import DISCARD

from app.audit import application_ref
from app.chain import (
    DEFAULT_RPC_URL, DEPLOYMENTS, RECEIPT_TIMEOUT_S, ChainError, NotConfigured, Step, connect, find_logs, no_step, start_block,
)

LOAN_TYPES = {"mortgage": 0, "heloc": 1}  # the contract's LoanType enum

_NOTE = [
    {"name": "applicationRef", "type": "bytes32"}, {"name": "borrowerRef", "type": "bytes32"},
    {"name": "principalCents", "type": "uint256"}, {"name": "aprBps", "type": "uint16"},
    {"name": "termMonths", "type": "uint16"}, {"name": "loanType", "type": "uint8"},
    {"name": "status", "type": "uint8"}, {"name": "mintedAt", "type": "uint64"}, {"name": "closedAt", "type": "uint64"},
]

# Only what al-core uses.
ABI = [
    {
        "type": "function", "name": "mint", "stateMutability": "nonpayable",
        "inputs": [
            {"name": "applicationRef", "type": "bytes32"}, {"name": "borrowerRef", "type": "bytes32"},
            {"name": "principalCents", "type": "uint256"}, {"name": "aprBps", "type": "uint16"},
            {"name": "termMonths", "type": "uint16"}, {"name": "loanType", "type": "uint8"},
        ],
        "outputs": [{"name": "tokenId", "type": "uint256"}],
    },
    {
        "type": "function", "name": "tokenOfApplication", "stateMutability": "view",
        "inputs": [{"name": "applicationRef", "type": "bytes32"}], "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "type": "function", "name": "noteOf", "stateMutability": "view",
        "inputs": [{"name": "tokenId", "type": "uint256"}],
        "outputs": [{"name": "", "type": "tuple", "components": _NOTE}],
    },
    {"type": "function", "name": "close", "stateMutability": "nonpayable", "inputs": [{"name": "tokenId", "type": "uint256"}], "outputs": []},
    {
        "type": "event", "name": "NoteClosed", "anonymous": False,
        "inputs": [
            {"name": "tokenId", "type": "uint256", "indexed": True},
            {"name": "applicationRef", "type": "bytes32", "indexed": True},
        ],
    },
    {
        "type": "event", "name": "NoteMinted", "anonymous": False,
        "inputs": [
            {"name": "tokenId", "type": "uint256", "indexed": True},
            {"name": "applicationRef", "type": "bytes32", "indexed": True},
            {"name": "borrowerRef", "type": "bytes32", "indexed": False},
            {"name": "principalCents", "type": "uint256", "indexed": False},
            {"name": "aprBps", "type": "uint16", "indexed": False},
            {"name": "termMonths", "type": "uint16", "indexed": False},
            {"name": "loanType", "type": "uint8", "indexed": False},
        ],
    },
    {  # ERC-721's own, emitted by every mint: read only to decode a mint's receipt
        "type": "event", "name": "Transfer", "anonymous": False,
        "inputs": [
            {"name": "from", "type": "address", "indexed": True},
            {"name": "to", "type": "address", "indexed": True},
            {"name": "tokenId", "type": "uint256", "indexed": True},
        ],
    },
]


@dataclass(frozen=True)
class NoteTerms:
    principal_cents: int
    apr_bps: int
    term_months: int
    loan_type: str  # "mortgage" or "heloc"
    borrower_ref: str  # 64 hex characters


@dataclass(frozen=True)
class Minted:
    token_id: int
    tx_hash: str
    contract_address: str
    already_minted: bool  # True when the note was already on the chain and this call only found it
    network: str = "localhost"  # the chain it is on (CHAIN_NETWORK), saved with the note so the apps can tell which explorer to use


@dataclass(frozen=True)
class Closed:
    token_id: int
    tx_hash: str
    closed_at: datetime  # the chain's own time for the close (the block it was in), so a retry saves the same value
    contract_address: str
    already_closed: bool  # True when the note was already closed and this call only found it
    network: str = "localhost"


STATUS_CLOSED = 2  # the contract's Status enum: None 0, Active 1, Closed 2
STATUS_NAMES = {0: "none", 1: "active", 2: "closed"}


@dataclass(frozen=True)
class OnChainNote:
    """A note as the contract's noteOf returns it now, field by field."""
    token_id: int
    application_ref: str  # 0x-hex
    borrower_ref: str  # 0x-hex
    principal_cents: int
    apr_bps: int
    term_months: int
    loan_type: int  # the LoanType enum: 0 mortgage, 1 heloc
    loan_type_name: str
    status: int  # the Status enum: 1 active, 2 closed
    status_name: str
    minted_at: int  # seconds since 1970, the mint block's time
    closed_at: int  # 0 until it is closed


def borrower_ref(uid: str, salt: str) -> str:
    """The borrower's reference on the chain: a salted SHA-256 of their uid, so the uid can't be read back from the note."""
    if not salt:
        raise NotConfigured("BORROWER_REF_SALT is not set")
    return hashlib.sha256((salt + uid).encode("utf-8")).hexdigest()


class LoanNotes:
    start_block = 0  # where looking up a past mint or close stops

    def __init__(self, w3: Web3, address: str, private_key: str, network: str = "localhost", start_block: int = 0):
        self.w3 = w3
        self.network = network
        self.start_block = start_block
        self.account = w3.eth.account.from_key(private_key)
        self.address = Web3.to_checksum_address(address)
        self.contract = w3.eth.contract(address=self.address, abi=ABI)

    @classmethod
    def from_env(cls, env: dict | None = None) -> "LoanNotes":
        env = os.environ if env is None else env
        key = env.get("CHAIN_MINTER_PRIVATE_KEY", "")
        if not key:
            raise NotConfigured("CHAIN_MINTER_PRIVATE_KEY is not set")
        network = env.get("CHAIN_NETWORK") or "localhost"  # an empty value, as .env.example has, means the default too
        address = env.get("LOAN_NOTE_ADDRESS", "")
        if not address:
            path = DEPLOYMENTS / f"{network}.json"
            try:
                address = json.loads(path.read_text())["LoanNote"]["address"]
            except (OSError, KeyError, ValueError):
                raise NotConfigured(f"LOAN_NOTE_ADDRESS is not set and {path.name} has no LoanNote address") from None
        return cls(connect(env.get("CHAIN_RPC_URL", DEFAULT_RPC_URL)), address, key, network, start_block(env, network))

    def mint(self, application_id: str, terms: NoteTerms, on_step: Step = no_step) -> Minted:
        """Mint the application's note, or return the one that is already there. A note with other terms is an error."""
        ref = bytes.fromhex(application_ref(application_id))
        existing = self._token_of(ref)
        if existing:
            return self._found(ref, existing, terms, on_step)

        args = (
            ref, bytes.fromhex(terms.borrower_ref), terms.principal_cents, terms.apr_bps, terms.term_months,
            LOAN_TYPES[terms.loan_type],
        )
        try:
            tx = self.contract.functions.mint(*args).build_transaction(
                # "pending" counts transactions still waiting to be mined, so two writes close together get different nonces
                {"from": self.account.address, "nonce": self.w3.eth.get_transaction_count(self.account.address, "pending")}
            )
            signed = self.account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
            sent = "0x" + tx_hash.hex().removeprefix("0x")
            on_step("note_sent", "Loan note mint sent", sent)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=RECEIPT_TIMEOUT_S)
        except ContractLogicError as exc:
            reason = str(getattr(exc, "message", None) or exc)[:200]
            if "AlreadyMinted" in reason:  # another request minted it between the check above and this send
                return self._found(ref, self._token_of(ref), terms, on_step)
            raise ChainError(f"the chain refused the loan note: {reason}") from None
        except (Web3Exception, OSError) as exc:
            raise ChainError(f"the loan note could not be minted: {type(exc).__name__}") from None
        if receipt["status"] != 1:
            raise ChainError("the chain rejected the loan note")
        try:
            # The receipt also has the ERC-721 Transfer log, which this ABI doesn't describe, so only NoteMinted is read.
            (event,) = self.contract.events.NoteMinted().process_receipt(receipt, errors=DISCARD)
        except (ValueError, Web3Exception):
            raise ChainError("the loan note was minted but its token id could not be read from the receipt") from None
        token_id = int(event["args"]["tokenId"])
        on_step("note_confirmed", f"Loan note minted: token {token_id}")
        return Minted(token_id, sent, self.address, already_minted=False, network=self.network)

    def close(self, application_id: str) -> Closed:
        """Close the application's note, or return the close that already happened. There must be a note to close.

        The contract closes a note once and never reopens it, so a close that reached the chain but not Firestore is
        picked up by the retry: the note is found already closed and its closing transaction is read back, never repeated.
        """
        ref = bytes.fromhex(application_ref(application_id))
        token_id = self._token_of(ref)
        if not token_id:
            raise ChainError("there is no loan note on the chain for this application")
        if self._note(token_id)[6] == STATUS_CLOSED:
            return self._closed(token_id)

        try:
            tx = self.contract.functions.close(token_id).build_transaction(
                {"from": self.account.address, "nonce": self.w3.eth.get_transaction_count(self.account.address, "pending")}
            )
            signed = self.account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=RECEIPT_TIMEOUT_S)
        except ContractLogicError as exc:
            reason = str(getattr(exc, "message", None) or exc)[:200]
            if "NotActive" in reason:  # another request closed it between the check above and this send
                return self._closed(token_id)
            raise ChainError(f"the chain refused to close the loan note: {reason}") from None
        except (Web3Exception, OSError) as exc:
            raise ChainError(f"the loan note could not be closed: {type(exc).__name__}") from None
        if receipt["status"] != 1:
            raise ChainError("the chain rejected the close of the loan note")
        return Closed(
            token_id, "0x" + tx_hash.hex().removeprefix("0x"), self._closed_at(self._note(token_id)), self.address,
            already_closed=False, network=self.network,
        )

    def read_note(self, application_id: str) -> OnChainNote | None:
        """The application's note read live from the contract (tokenOfApplication, then noteOf), or None if it has none."""
        token_id = self._token_of(bytes.fromhex(application_ref(application_id)))
        if not token_id:
            return None
        note = self._note(token_id)
        loan_names = {code: name for name, code in LOAN_TYPES.items()}
        return OnChainNote(
            token_id=token_id, application_ref="0x" + bytes(note[0]).hex(), borrower_ref="0x" + bytes(note[1]).hex(),
            principal_cents=int(note[2]), apr_bps=int(note[3]), term_months=int(note[4]),
            loan_type=int(note[5]), loan_type_name=loan_names.get(int(note[5]), "unknown"),
            status=int(note[6]), status_name=STATUS_NAMES.get(int(note[6]), "unknown"),
            minted_at=int(note[7]), closed_at=int(note[8]),
        )

    def _note(self, token_id: int):
        try:
            return self.contract.functions.noteOf(token_id).call()
        except (ContractLogicError, Web3Exception, OSError) as exc:
            raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None

    @staticmethod
    def _closed_at(note) -> datetime:
        return datetime.fromtimestamp(int(note[8]), tz=timezone.utc)

    def _closed(self, token_id: int) -> Closed:
        """A note that is already closed, with the transaction that closed it."""
        note = self._note(token_id)
        try:
            events = find_logs(self.w3, self.contract.events.NoteClosed(), {"tokenId": token_id}, self.start_block)
        except (ContractLogicError, Web3Exception, OSError) as exc:
            raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None
        if note[6] != STATUS_CLOSED or not events:
            raise ChainError("the loan note is closed but the transaction that closed it could not be found")
        return Closed(
            token_id, "0x" + events[0]["transactionHash"].hex().removeprefix("0x"), self._closed_at(note), self.address,
            already_closed=True, network=self.network,
        )

    def _token_of(self, ref: bytes) -> int:
        try:
            return int(self.contract.functions.tokenOfApplication(ref).call())
        except (ContractLogicError, Web3Exception, OSError) as exc:
            raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None

    def _found(self, ref: bytes, token_id: int, terms: NoteTerms, on_step: Step) -> Minted:
        """The note already on the chain for this application, after checking it is the one these terms describe."""
        try:
            note = self.contract.functions.noteOf(token_id).call()
            events = find_logs(self.w3, self.contract.events.NoteMinted(), {"applicationRef": ref}, self.start_block)
        except (ContractLogicError, Web3Exception, OSError) as exc:
            raise ChainError(f"the chain could not be read: {type(exc).__name__}") from None
        on_chain = (note[2], note[3], note[4], note[5], bytes(note[1]).hex())
        wanted = (terms.principal_cents, terms.apr_bps, terms.term_months, LOAN_TYPES[terms.loan_type], terms.borrower_ref)
        if on_chain != wanted:
            raise ChainError("a loan note with different terms already exists for this application")
        if not events:
            raise ChainError("the loan note exists but the transaction that minted it could not be found")
        tx_hash = "0x" + events[0]["transactionHash"].hex().removeprefix("0x")
        on_step("note_already_minted", f"Loan note already on the chain: token {token_id}", tx_hash)
        return Minted(token_id, tx_hash, self.address, already_minted=True, network=self.network)
