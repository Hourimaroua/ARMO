"""
blockchain/transaction.py : structure d'une transaction et règle coinbase.

Champs :
  - sender    : clé publique hexadécimale (ou "COINBASE" pour la récompense de minage)
  - recipient : clé publique hexadécimale du destinataire
  - amount    : montant entier strictement positif (jamais float)
  - nonce     : compteur par expéditeur démarrant à 0 (protection contre le rejeu)
  - timestamp : horodatage Unix entier (secondes)
  - scheme    : "ecdsa" ou "eddsa" (ou "" pour une coinbase)
  - signature : signature hexadécimale (vide pour une coinbase)
"""
from dataclasses import dataclass
import hashlib
import json
import time

from .signing import get_scheme

COINBASE_SENDER = "COINBASE"
COINBASE_REWARD = 50


def _est_entier_strict(valeur) -> bool:
    """Vrai uniquement pour un int (exclut bool et float)."""
    return isinstance(valeur, int) and not isinstance(valeur, bool)


@dataclass
class Transaction:
    """Représente un transfert de valeur (ou une récompense coinbase)."""
    sender: str
    recipient: str
    amount: int
    nonce: int
    timestamp: int
    scheme: str
    signature: str = ""

    def is_coinbase(self) -> bool:
        """Indique si la transaction est une récompense de minage."""
        return self.sender == COINBASE_SENDER

    @classmethod
    def create_coinbase(
        cls,
        miner_pubkey: str,
        block_index: int,
        reward: int = COINBASE_REWARD,
        timestamp: int | None = None,
    ) -> "Transaction":
        """Construit la transaction coinbase placée en tête d'un bloc miné."""
        if not isinstance(miner_pubkey, str) or not miner_pubkey.strip():
            raise ValueError("La clé publique du mineur est invalide.")
        if not _est_entier_strict(reward) or reward <= 0:
            raise ValueError("La récompense coinbase doit être un entier positif.")
        if timestamp is None:
            timestamp = int(time.time())
        return cls(
            sender=COINBASE_SENDER,
            recipient=miner_pubkey.strip().lower(),
            amount=reward,
            nonce=int(block_index),
            timestamp=int(timestamp),
            scheme="",
            signature="",
        )

    def _payload_dict(self) -> dict:
        """Dictionnaire canonique des champs signés (tout sauf la signature)."""
        return {
            "amount": self.amount,
            "nonce": self.nonce,
            "recipient": self.recipient,
            "scheme": self.scheme,
            "sender": self.sender,
            "timestamp": self.timestamp,
        }

    def signing_bytes(self) -> bytes:
        """JSON canonique (clés triées, sans espaces, UTF-8) des champs hors signature."""
        if not _est_entier_strict(self.amount):
            raise ValueError("Le montant doit être un entier (jamais un flottant).")
        if not _est_entier_strict(self.nonce):
            raise ValueError("Le nonce doit être un entier.")
        if not _est_entier_strict(self.timestamp):
            raise ValueError("L'horodatage doit être un entier.")
        return json.dumps(
            self._payload_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")

    def tx_id(self) -> str:
        """Identifiant unique : SHA-256(signing_bytes + signature_bytes)."""
        raw = self.signing_bytes()
        try:
            sig_bytes = bytes.fromhex(self.signature) if self.signature else b""
        except ValueError:
            # Si la signature a été altérée en texte non-hex, on hash la chaîne brute
            # afin que tx_id() change aussi et que validate() ne plante pas.
            sig_bytes = self.signature.encode("utf-8", errors="replace")
        return hashlib.sha256(raw + sig_bytes).hexdigest()

    def sign(self, private_key: bytes) -> str:
        """Signe la transaction avec la clé privée fournie (octets) selon self.scheme."""
        if self.is_coinbase():
            raise ValueError("Une transaction coinbase ne se signe pas.")
        adaptateur = get_scheme(self.scheme)
        sig_bytes = adaptateur.signer(self.signing_bytes(), private_key)
        self.signature = sig_bytes.hex()
        return self.signature

    def verify(self) -> bool:
        """Vérifie cryptographiquement la signature de la transaction."""
        if self.is_coinbase():
            return False
        if not self.signature or not self.sender:
            return False
        try:
            adaptateur = get_scheme(self.scheme)
            sig_bytes = bytes.fromhex(self.signature)
            pub_bytes = bytes.fromhex(self.sender)
            message = self.signing_bytes()
        except ValueError:
            return False
        return bool(adaptateur.verifier(message, sig_bytes, pub_bytes))

    def to_dict(self) -> dict:
        """Sérialise la transaction en dictionnaire JSON."""
        data = self._payload_dict()
        data["signature"] = self.signature
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        """Reconstruit une transaction depuis un dictionnaire."""
        if not isinstance(data, dict):
            raise ValueError("Une transaction doit être un objet JSON.")
        return cls(
            sender=str(data.get("sender", "")),
            recipient=str(data.get("recipient", "")),
            amount=data.get("amount", 0),
            nonce=data.get("nonce", 0),
            timestamp=data.get("timestamp", 0),
            scheme=str(data.get("scheme", "")),
            signature=str(data.get("signature", "")),
        )
