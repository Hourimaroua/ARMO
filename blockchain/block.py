"""
blockchain/block.py : structure d'un bloc et hachage canonique de l'en-tête.

Le hash du bloc est SHA-256 du JSON canonique de l'en-tête :
    (index, timestamp, previous_hash, merkle_root, difficulty, nonce)
"""
from dataclasses import dataclass, field
import hashlib
import json

from .merkle import calculer_racine_merkle
from .transaction import Transaction


@dataclass
class Block:
    """Bloc de la blockchain."""
    index: int
    timestamp: int
    previous_hash: str
    merkle_root: str
    difficulty: int
    nonce: int = 0
    transactions: list[Transaction] = field(default_factory=list)
    hash: str = ""

    def header_dict(self) -> dict:
        """Champs de l'en-tête entrant dans le calcul du hash."""
        return {
            "difficulty": self.difficulty,
            "index": self.index,
            "merkle_root": self.merkle_root,
            "nonce": self.nonce,
            "previous_hash": self.previous_hash,
            "timestamp": self.timestamp,
        }

    def compute_merkle_root(self) -> str:
        """Recalcule la racine de Merkle à partir des transactions actuelles."""
        return calculer_racine_merkle(tx.tx_id() for tx in self.transactions)

    def compute_hash(self) -> str:
        """Calcule SHA-256 du JSON canonique de l'en-tête."""
        payload = json.dumps(
            self.header_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def to_dict(self) -> dict:
        """Sérialise le bloc complet en dictionnaire JSON."""
        data = self.header_dict()
        data["transactions"] = [tx.to_dict() for tx in self.transactions]
        data["hash"] = self.hash
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Block":
        """Reconstruit un bloc depuis un dictionnaire."""
        if not isinstance(data, dict):
            raise ValueError("Un bloc doit être un objet JSON.")
        transactions = [Transaction.from_dict(t) for t in data.get("transactions", [])]
        return cls(
            index=int(data["index"]),
            timestamp=int(data["timestamp"]),
            previous_hash=str(data["previous_hash"]),
            merkle_root=str(data["merkle_root"]),
            difficulty=int(data["difficulty"]),
            nonce=int(data.get("nonce", 0)),
            transactions=transactions,
            hash=str(data.get("hash", "")),
        )
